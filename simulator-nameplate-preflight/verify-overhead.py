from pathlib import Path
import re,statistics,sys
root=Path(sys.argv[1]); results={}
for mode in ("off","on"):
    rows=[]
    for i in (1,2,3):
        s=(root/f"overhead-{mode}-{i}.txt").read_text(errors="replace")
        assert "PREFLIGHT_OVERHEAD_COMPLETE" in s and not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s)
        m=re.search(r"^PREFLIGHT_OVERHEAD (.+)$",s,re.M)
        assert m,m
        r=list(map(float,m[1].split()))
        assert len(r)==6 and min(r)>0 and r[2]/r[1]>2 and r[4]/r[3]>2,r
        rows.append(r)
    results[mode]=[statistics.median(r[i] for r in rows) for i in range(6)]
print("PREFLIGHT_OVERHEAD_MEDIANS",results)
print("PREFLIGHT_OVERHEAD_RATIO",[a/b for a,b in zip(results["on"],results["off"])])
print("PREFLIGHT_OVERHEAD_DIAGNOSTIC_COMPLETE")
