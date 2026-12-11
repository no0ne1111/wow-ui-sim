
#[cfg(test)]
mod table_storage_churn_calibration {
    use super::*;
    fn bytes(state:&LuaState, owner:u32)->u64 {
        state.gc.memory_samples().get(&owner).map_or(0,|x|x.table_storage_bytes)
    }
    #[test]
    fn table_storage_requests_survive_collection_and_owner_switch() {
        let mut state=LuaState::new();
        state.gc.enable_memory_accounting();
        state.gc.set_memory_owner(12);
        let table=state.gc.alloc_table(Table::new());
        assert_eq!(bytes(&state,12),0);
        state.gc.set_memory_owner(34);
        for i in 1..=4096 {
            state.gc.tables.get_mut(table).unwrap()
                .raw_set(Val::Num(i as f64),Val::Bool(true),&state.gc.string_arena).unwrap();
        }
        let array=bytes(&state,12);
        assert!(array>=4096*std::mem::size_of::<Val>() as u64);
        assert_eq!(bytes(&state,34),0);
        for i in 1..=4096 {
            state.gc.tables.get_mut(table).unwrap()
                .raw_set(Val::Num(i as f64),Val::Bool(false),&state.gc.string_arena).unwrap();
        }
        assert_eq!(bytes(&state,12),array);
        for i in 1..=1024 {
            let key=state.gc.intern_string(format!("churn-key-{i}").as_bytes());
            state.gc.tables.get_mut(table).unwrap()
                .raw_set(Val::Str(key),Val::Num(1.0),&state.gc.string_arena).unwrap();
        }
        let total=bytes(&state,12);
        assert!(total>array);
        assert_eq!(bytes(&state,34),0);
        state.gc.set_memory_owner(0);
        state.full_gc().unwrap();
        assert!(!state.gc.tables.is_valid(table));
        assert_eq!(bytes(&state,12),total);
        assert_eq!(state.gc.memory_samples()[&12].live_objects,0);
        println!("TABLE_CHURN_ARRAY {array} TOTAL {total}");
    }
    #[test]
    fn presized_table_initial_storage_not_double_counted() {
        let mut state=LuaState::new();
        state.gc.enable_memory_accounting();
        state.gc.set_memory_owner(56);
        let table=state.gc.alloc_table(Table::with_sizes(2048,0));
        assert_eq!(bytes(&state,56),0);
        state.gc.tables.get_mut(table).unwrap().ensure_array_capacity(2048);
        assert_eq!(bytes(&state,56),0);
        state.gc.tables.get_mut(table).unwrap().ensure_array_capacity(4096);
        assert!(bytes(&state,56)>=4096*std::mem::size_of::<Val>() as u64);
        let before=bytes(&state,56);
        state.full_gc().unwrap();
        assert_eq!(bytes(&state,56),before);
        state.gc.set_memory_owner(78);
        let table2=state.gc.alloc_table(Table::new());
        state.gc.tables.get_mut(table2).unwrap().ensure_array_capacity(256);
        assert!(bytes(&state,78)>0);
        assert_eq!(bytes(&state,56),before);
    }
}
