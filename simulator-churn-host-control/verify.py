from pathlib import Path
import re,sys,statistics
root=Path(sys.argv[1])
kind=sys.argv[2]
if kind=="ownership":
    for i in (1,2,3):
        s=(root/f"ownership-{i}.txt").read_text(errors="replace")
        assert "CHURN_HOST_COMPLETE" in s and not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s),f"run {i}: incomplete or error"
        rows={}
        for line in s.splitlines():
            if line.startswith("CHURN_OWNER "):
                _,phase,owner,*nums=line.split()
                rows[phase,owner]=tuple(map(int,nums))
        assert len(rows)==27,rows
        def delta(p,q,n,k=0): return rows[p,"Churn"+n][k]-rows[q,"Churn"+n][k]
        assert delta("nested","base","Light")>=512*1024
        assert delta("nested","base","Heavy")>=512*1024
        assert abs(delta("nested","base","Idle"))<32768
        assert abs(delta("released","base","Light"))<32768
        assert abs(delta("released","base","Heavy"))<32768
        assert delta("caught","released","Heavy")>=256*1024
        assert abs(delta("caught","released","Light"))<32768
        assert delta("retain","cleared","Heavy",4)>=8192*8
        # Wrapper housekeeping can allocate small tables on every callback.
        assert 0<=delta("overwrite","retain","Heavy",4)<4096
        assert delta("tables","empty","Heavy",4)>=5*8192*8
        assert abs(delta("tables","empty","Heavy"))<32768
        assert abs(delta("tables","empty","Idle"))<32768
        print("CHURN_HOST_PASS",i,"nested_light",delta("nested","base","Light"),"nested_heavy",delta("nested","base","Heavy"),"table_requests",delta("tables","empty","Heavy",4))
else:
    med={}
    for mode in ("off","on"):
        rows=[]
        for i in (1,2,3):
            s=(root/f"heavy-{mode}-{i}.txt").read_text(errors="replace")
            assert "CHURN_HEAVY_COMPLETE" in s and not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s)
            m=re.search(r"^CHURN_HEAVY (.+)$",s,re.M)
            assert m
            row=list(map(float,m[1].split()))
            assert len(row)==3 and min(row)>0
            rows.append(row)
        med[mode]=[statistics.median(r[i] for r in rows) for i in range(3)]
    print("CHURN_HEAVY_MEDIANS",med)
    print("CHURN_HEAVY_RATIOS",[a/b for a,b in zip(med["on"],med["off"])])
print("CHURN_FINAL_CONTROL_COMPLETE",kind)
