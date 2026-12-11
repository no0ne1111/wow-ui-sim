from pathlib import Path
import re,sys
root=Path(sys.argv[1])
for i in range(1,4):
    s=(root/f"memory-{i}.txt").read_text(errors="replace")
    assert "MEMORY_HOST_CONTROL_COMPLETE" in s and not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s), f"run {i}: incomplete or error"
    rows={}
    for l in s.splitlines():
        if l.startswith("MEM_OWNER "):
            _,phase,owner,*nums=l.split()
            rows[phase,owner]=tuple(map(int,nums))
    assert len(rows)==21,rows
    def row(phase,name):return rows[phase,"Memory"+name]
    def delta(p,q,n,k=0):return row(p,n)[k]-row(q,n)[k]
    # Large retained payloads must be charged to their actual host owner.
    assert row("baseline","Heavy")[0]-row("baseline","Light")[0]>200000
    assert delta("frame","baseline","Heavy")>=2048*1024
    assert abs(delta("frame","baseline","Light"))<32768
    assert abs(delta("frame","baseline","Idle"))<32768
    assert abs(delta("release","baseline","Heavy"))<32768
    assert delta("event","release","Light")>=512*1024
    assert abs(delta("event","release","Heavy"))<32768
    assert delta("timer","event","Heavy")>=512*1024
    assert abs(delta("timer","event","Light"))<32768
    assert abs(delta("released","baseline","Heavy"))<32768
    assert abs(delta("released","baseline","Light"))<32768
    assert delta("churn","released","Heavy",1)>=5*512*1024
    assert abs(delta("churn","released","Heavy"))<32768
    assert abs(delta("churn","released","Idle"))<32768
    print("HOST_MEMORY_ROUND_PASS",i,"frame_retained_bytes",delta("frame","baseline","Heavy"),"churn_initial_allocation_bytes",delta("churn","released","Heavy",1),flush=True)
print("HOST_MEMORY_CALIBRATION_PASSED")
