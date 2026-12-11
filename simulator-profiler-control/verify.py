from pathlib import Path
import math,statistics,sys,re
root=Path(sys.argv[1])
runs=[]
for i in range(1,4):
    p=root/f"round-{i}.txt"
    s=p.read_text(errors="replace")
    assert "PROFILER_CALIBRATION_COMPLETE" in s, f"round {i}: incomplete"
    assert not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s),f"round {i}: Lua errors"
    cpu={}
    mem={}
    for l in s.splitlines():
        if l.startswith("CAL_CPU "):
            _,phase,addon,n,total,peak,avg,recent,pmax=l.split()
            cpu[phase,addon]=dict(n=int(n),total=float(total),peak=float(peak),avg=float(avg),recent=float(recent),pmax=float(pmax))
        if l.startswith("CAL_MEM "):
            _,phase,*values=l.split()
            mem[phase]=values
    assert len(cpu)==12 and len(mem)==10,(len(cpu),len(mem))
    a=cpu["steady","ProfilerLight"]; b=cpu["steady","ProfilerHeavy"]; idle=cpu["steady","ProfilerIdle"]; spike=cpu["spike","ProfilerHeavy"]
    assert a["n"]==b["n"]==idle["n"]==120
    assert all(math.isfinite(v) and v>=0 for r in cpu.values() for v in r.values())
    result={"round":i,"direct_work_ratio":b["total"]/max(a["total"],1e-12),"reported_recent_ratio":b["recent"]/max(a["recent"],1e-12),"reported_peak":spike["pmax"],"direct_spike_peak":spike["peak"],"reported_spike_growth":spike["pmax"]/max(b["pmax"],1e-12),"idle_recent":idle["recent"],"light_recent":a["recent"],"heavy_recent":b["recent"],"memory":mem}
    print("CALIBRATION_ROUND",result,flush=True)
    runs.append(result)
# Diagnostic, not an acceptance claim. Do not equate wall-clock sampling
# or global GC bytes with real game CPU or addon-attributed allocation churn.
def classify(r):
    return r["direct_work_ratio"]>1.5 and r["reported_recent_ratio"]>1.5 and r["reported_peak"]>0 and r["reported_spike_growth"]>1.5 and r["idle_recent"]<r["light_recent"]<r["heavy_recent"]
print("CPU_DIRECTIONAL_CHECK", [classify(r) for r in runs])
print("CPU_RECENT_MEDIANS_MS", {k:statistics.median(r[k] for r in runs) for k in ("idle_recent","light_recent","heavy_recent")})
print("CPU_PEAK_MEDIAN_MS",statistics.median(r["reported_peak"] for r in runs))
print("MEMORY_READINGS", [r["memory"] for r in runs])
print("CALIBRATION_DIAGNOSTIC_COMPLETE")
