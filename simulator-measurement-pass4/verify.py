"""Compare real elapsed synthetic workload timings, never broken fallback LastTime.
Memory accounting modes are independent. Timing ratios are descriptive, not WoW equivalence.
"""
from pathlib import Path
import re, statistics, sys
root=Path(sys.argv[1])
phases=["arithmetic","nested","create","pool1","churn1","cleanup1","pool2","churn2","cleanup2","pool3","churn3","cleanup3","auras"]
names=["MeasurementActor","MeasurementChild"]
def read(path):
    s=path.read_text(errors="replace")
    assert not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:|script ran too long|stack traceback:",s),path
    return s
rows={}
native={}
for build in ("fallback","candidate"):
    for mode in (0,1):
        for r in (1,2,3):
            s=read(root/f"{build}-{mode}-{r}.txt")
            assert "MEASURE COMPLETE" in s
            timings={}; mem={}; ledger={}; parts={}; cpu={}
            for line in s.splitlines():
                p=line.split()
                if len(p)<3 or p[0]!="MEASURE": continue
                if p[1]=="PHASE": timings[p[2]]=list(map(float,p[3:]))
                elif p[1]=="MEM": mem[p[2],p[3]]=float(p[4])
                elif p[1]=="LEDGER": ledger[p[2],p[3]]=list(map(float,p[4:]))
                elif p[1]=="PARTITION": parts[p[2],p[3]]=list(map(float,p[4:]))
                elif p[1]=="CPU": cpu[p[2],p[3]]=list(map(float,p[4:]))
            assert set(timings)==set(phases)
            assert len(cpu)==len(phases)*2
            assert len(mem)==(len(phases)+2)*2
            assert all(v[0]==60 and v[1]>0 for v in timings.values())
            assert bool(ledger)==bool(mode)
            assert bool(parts)==(build=="candidate" and mode==1)
            if mode:
                for k,v in ledger.items():
                    assert abs(v[0]-mem[k]*1024)<0.001
                for k,v in parts.items():
                    assert v[0]==ledger[k][0] and 0<=v[2]<=v[1]<=v[0] and v[1]+v[3]==v[0]
                actor="MeasurementActor"
                assert all(abs(mem[f"cleanup{i}",actor]-mem["create",actor])<64 for i in (1,2,3))
            if build=="candidate":
                assert cpu["arithmetic","MeasurementActor"][3]>0
                assert cpu["nested","MeasurementChild"][3]>0
            else:
                assert cpu["arithmetic","MeasurementActor"][3]==0
            rows[build,mode,r]=(timings,mem,parts)
    for r in (1,2,3):
        s=read(root/f"native-{build}-{r}.txt")
        assert "PREFLIGHT_STRESS_COMPLETE 40 60 20" in s
        m=re.search(r"^FINAL_NATIVE_ELAPSED (\d+\.\d+)$",s,re.M)
        assert m
        native[build,r]=float(m[1])
def med(values): return statistics.median(values)
for p in phases:
    a=med(rows["fallback",0,r][0][p][1] for r in (1,2,3))
    b=med(rows["candidate",0,r][0][p][1] for r in (1,2,3))
    on=med(rows["candidate",1,r][0][p][1] for r in (1,2,3))
    print("FINAL_TIMING",p,round(a,6),round(b,6),round((b/a-1)*100,3),round((on/b-1)*100,3))
a=med(native["fallback",r] for r in (1,2,3))
b=med(native["candidate",r] for r in (1,2,3))
print("FINAL_NATIVE",round(a,6),round(b,6),round((b/a-1)*100,3))
for p in ("idle","create","cleanup1","cleanup2","cleanup3","final"):
    for name in names:
        a=med(rows["fallback",1,r][1][p,name]*1024 for r in (1,2,3))
        v=[med(rows["candidate",1,r][2][p,name][i] for r in (1,2,3)) for i in range(5)]
        print("FINAL_MEMORY",p,name,round(a),*[round(x) for x in v])
print("FINAL_MATCHED_CONTROLS_PASSED 12 synthetic sessions 6 native sessions")
