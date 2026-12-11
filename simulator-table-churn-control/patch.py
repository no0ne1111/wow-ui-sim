from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, old, new, n=1):
    p=root/path
    s=p.read_text()
    assert s.count(old)==n,(path,old,s.count(old),n)
    p.write_text(s.replace(old,new,n))
t="src/vm/table.rs"
s="src/vm/state.rs"
a="src/vm/gc/arena.rs"
edit(t,"    read_only: bool,\n}","    read_only: bool,\n    storage_ledger: Option<std::sync::Arc<std::sync::atomic::AtomicU64>>,\n}")
edit(t,"read_only: false,","read_only: false,\n                storage_ledger: None,",3)
edit(t,"    /// Diagnostic size of the table shell and direct array/hash storage.",'''    pub(crate) fn set_storage_ledger(&mut self, ledger: std::sync::Arc<std::sync::atomic::AtomicU64>) {
        self.storage_ledger = Some(ledger);
    }

    #[inline]
    fn record_storage_request(&self, bytes: usize) {
        if let Some(ledger) = &self.storage_ledger {
            use std::sync::atomic::Ordering::Relaxed;
            let _ = ledger.fetch_update(Relaxed, Relaxed, |old| Some(old.saturating_add(bytes as u64)));
        }
    }

    #[inline]
    fn record_array_growth(&self, before: usize) {
        if self.array.capacity() > before {
            self.record_storage_request(self.array.capacity() * std::mem::size_of::<Val>());
        }
    }

    /// Diagnostic size of the table shell and direct array/hash storage.''')
for statement in ("self.array.resize(min_size, Val::Nil);","self.array.resize(new_array_size, Val::Nil);","self.array.push(value);"):
    edit(t,"            "+statement,"            let before = self.array.capacity();\n            "+statement+"\n            self.record_array_growth(before);")
edit(t,"            let new_nodes = vec![Node::empty(); actual_size as usize];","            let new_nodes = vec![Node::empty(); actual_size as usize];\n            self.record_storage_request(new_nodes.capacity() * std::mem::size_of::<Node>());")
edit(t,"        self.nodes = vec![Node::empty(); 2];","        self.nodes = vec![Node::empty(); 2];\n        self.record_storage_request(self.nodes.capacity() * std::mem::size_of::<Node>());")
edit(a,"    pub new_bytes: u64,\n}","    pub new_bytes: u64,\n    /// Table backing allocation/reallocation request bytes after initial creation.\n    pub table_storage_bytes: u64,\n}")
edit(a,"        self.new_bytes = self.new_bytes.saturating_add(other.new_bytes);","        self.new_bytes = self.new_bytes.saturating_add(other.new_bytes);\n        self.table_storage_bytes = self.table_storage_bytes.saturating_add(other.table_storage_bytes);")
edit(s,"    memory_owner: Option<u32>,","    memory_owner: Option<u32>,\n    table_storage_ledgers: std::collections::BTreeMap<u32, std::sync::Arc<std::sync::atomic::AtomicU64>>,")
edit(s,"            memory_owner: None,","            memory_owner: None,\n            table_storage_ledgers: std::collections::BTreeMap::new(),")
edit(s,"    pub fn alloc_table(&mut self, table: Table) -> GcRef<Table> {\n        let est",'''    pub fn alloc_table(&mut self, mut table: Table) -> GcRef<Table> {
        if let Some(owner) = self.memory_owner {
            let ledger = self.table_storage_ledgers.entry(owner).or_default().clone();
            table.set_storage_ledger(ledger);
        }
        let est''')
edit(s,"        self.threads.memory_samples(&mut out);\n        out","        self.threads.memory_samples(&mut out);\n        for (&owner, ledger) in &self.table_storage_ledgers {\n            out.entry(owner).or_default().table_storage_bytes = ledger.load(std::sync::atomic::Ordering::Relaxed);\n        }\n        out")
