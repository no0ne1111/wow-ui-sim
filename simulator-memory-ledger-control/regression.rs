
#[cfg(test)]
mod owner_memory_calibration {
    use super::*;
    use super::super::gc::arena::ArenaMemorySample;
    fn sample(state: &LuaState, owner: u32) -> ArenaMemorySample {
        state.gc.memory_samples().get(&owner).copied().unwrap_or_default()
    }

    #[test]
    fn disabled_is_inert_and_enable_is_idempotent() {
        let mut state = LuaState::new();
        assert_eq!(state.gc.set_memory_owner(17), None);
        assert!(state.gc.memory_samples().is_empty());
        state.gc.enable_memory_accounting();
        assert!(sample(&state,0).live_objects > 0);
        assert_eq!(state.gc.set_memory_owner(17), Some(0));
        let _ = state.gc.intern_string(b"owner-memory-unique-17");
        let prior = sample(&state,17);
        assert_eq!(prior.new_objects,1);
        state.gc.enable_memory_accounting();
        assert_eq!(sample(&state,17),prior);
        assert_eq!(state.gc.set_memory_owner(0),Some(17));
    }

    #[test]
    fn retained_payload_survives_gc_and_releases_to_correct_owner() {
        let mut state = LuaState::new();
        state.gc.enable_memory_accounting();
        state.gc.set_memory_owner(11);
        let table = state.gc.alloc_table(Table::with_sizes(2048,0));
        let key = state.gc.intern_string(b"accounted-root");
        state.gc.tables.get_mut(state.global).unwrap()
            .raw_set(Val::Str(key),Val::Table(table),&state.gc.string_arena).unwrap();
        for i in 1..=2048 {
            let mut payload = vec![b'x';1024];
            payload[..8].copy_from_slice(&(i as u64).to_le_bytes());
            let reference = state.gc.intern_string(&payload);
            state.gc.tables.get_mut(table).unwrap()
                .raw_set(Val::Num(i as f64),Val::Str(reference),&state.gc.string_arena).unwrap();
        }
        let prior = sample(&state,11);
        assert!(prior.live_bytes >= 2048*1024);
        state.gc.set_memory_owner(22);
        let shared = state.gc.intern_string(b"accounted-root");
        assert_eq!(shared,key);
        assert_eq!(sample(&state,22).new_objects,0,"dedup must not charge second owner");
        let other = state.gc.intern_string(b"owner-22-permanent");
        state.gc.tables.get_mut(state.global).unwrap()
            .raw_set(Val::Str(other),Val::Bool(true),&state.gc.string_arena).unwrap();
        let unaffected = sample(&state,22);
        state.gc.set_memory_owner(0);
        state.full_gc().unwrap();
        let retained = sample(&state,11);
        assert!(retained.live_bytes >= 2048*1024);
        assert_eq!(retained.new_bytes,prior.new_bytes);
        assert_eq!(sample(&state,22),unaffected);
        state.gc.tables.get_mut(state.global).unwrap()
            .raw_set(Val::Str(key),Val::Nil,&state.gc.string_arena).unwrap();
        state.full_gc().unwrap();
        let released = sample(&state,11);
        assert!(released.live_bytes < 4096,"retained objects after release: {released:?}");
        assert_eq!(released.new_bytes,prior.new_bytes);
        assert_eq!(sample(&state,22),unaffected);
        println!("MEMORY_LEDGER_RETAINED {} RELEASED {} NEW {}",retained.live_bytes,released.live_bytes,released.new_bytes);
    }

    #[test]
    fn slot_reuse_and_table_growth_are_accounted_without_double_charge() {
        let mut state=LuaState::new();
        state.gc.enable_memory_accounting();
        state.gc.set_memory_owner(10);
        let old=state.gc.alloc_table(Table::new());
        let before=sample(&state,10);
        state.full_gc().unwrap();
        assert!(!state.gc.tables.is_valid(old));
        assert_eq!(sample(&state,10).live_objects,0);
        state.gc.set_memory_owner(20);
        let new=state.gc.alloc_table(Table::new());
        let initial=sample(&state,20);
        for i in 1..=1024 {
            state.gc.tables.get_mut(new).unwrap()
                .raw_set(Val::Num(i as f64),Val::Num(1.0),&state.gc.string_arena).unwrap();
        }
        let grown=sample(&state,20);
        assert!(grown.live_bytes >= initial.live_bytes+1024*std::mem::size_of::<Val>() as u64);
        assert_eq!(grown.new_bytes,initial.new_bytes,"new-object counter does not claim resizing");
        assert_eq!(sample(&state,10).new_bytes,before.new_bytes);
        assert_eq!(sample(&state,10).live_objects,0);
        state.gc.set_memory_owner(0);
        state.full_gc().unwrap();
        assert_eq!(sample(&state,20).live_objects,0);
        assert_eq!(sample(&state,20).new_bytes,initial.new_bytes);
    }
}
