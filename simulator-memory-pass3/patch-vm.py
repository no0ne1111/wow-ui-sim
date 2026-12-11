"""Add a read-only diagnostic partition of backed frame-table storage.
No allocation, GC scheduling, security or table behavior is changed.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old[:100],s.count(old))
    p.write_text(s.replace(old,new,1))

replace("src/vm/table.rs",
'''    /// Diagnostic size of the table shell and direct array/hash storage.''',
'''    /// Direct storage of a backed table and the vacant hash capacity within it.
    /// This is a simulator representation diagnostic, not native WoW memory.
    pub(crate) fn accounted_backed_table_storage(&self) -> Option<(usize, usize)> {
        self.backing()?;
        // A non-nil key is counted as occupied even if its value is nil:
        // tombstones and active slots are not described as vacant.
        let occupied = self.nodes.iter().filter(|node| !node.key.is_nil()).count();
        let vacant = self.nodes.capacity().saturating_sub(occupied)
            * std::mem::size_of::<Node>();
        Some((self.accounted_memory_bytes(), vacant))
    }

    /// Diagnostic size of the table shell and direct array/hash storage.''')
replace("src/vm/gc/arena.rs",
'''    /// Returns the number of occupied slots.
    #[inline]
    pub fn len''',
'''    pub(crate) fn memory_live_partition(
        &self,
        out: &mut std::collections::BTreeMap<u32, (u64, u64)>,
        measure: impl Fn(&T) -> Option<(usize, usize)>,
    ) {
        let Some(memory) = self.memory.as_ref() else { return; };
        for (reference, value, _) in self.iter() {
            if let Some((total, vacant)) = measure(value) {
                let owner = memory.owners[reference.index() as usize];
                let row = out.entry(owner).or_default();
                row.0 = row.0.saturating_add(total as u64);
                row.1 = row.1.saturating_add(vacant as u64);
            }
        }
    }

    /// Returns the number of occupied slots.
    #[inline]
    pub fn len''')
replace("src/vm/state.rs",
'''    /// Returns the total number of live GC-managed objects across all arenas.''',
'''    /// Partition live backed-table storage by original allocation owner.
    /// Counts unused hash backing separately, without changing the raw ledger.
    pub fn memory_backed_table_samples(&self) -> std::collections::BTreeMap<u32, (u64, u64)> {
        let mut out = std::collections::BTreeMap::new();
        self.tables.memory_live_partition(&mut out, Table::accounted_backed_table_storage);
        out
    }

    /// Returns the total number of live GC-managed objects across all arenas.''')
