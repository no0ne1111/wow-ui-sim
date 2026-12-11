from pathlib import Path
import re,sys
root=Path(sys.argv[1])
for round in (1,2,3):
    s=(root/f"stress-{round}.txt").read_text(errors="replace")
    assert "PREFLIGHT_STRESS_COMPLETE 40 60 20" in s, f"round {round}: missing completion marker"
    assert not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",s), f"round {round}: Lua errors"
    assert re.findall(r"^PREFLIGHT_ACTIVE (\d+)$",s,re.M)==["10","20","40","20","40","40"]
    lines=s.splitlines()
    for i in range(1,41):
        name=f"PreflightPlate{i:02d}"
        idx=next((j for j,l in enumerate(lines) if l.startswith(name+" [Frame]") and " visible " in l),None)
        assert idx is not None, f"round {round}: root {name} missing"
        parents=[]; counts=[]; icons=0
        for l in lines[idx+1:]:
            if not l.startswith(" "): break
            indent=len(l)-len(l.lstrip())
            m=re.match(r"^\s+.* \[(\w+)\] \(\d+x\d+\)(?: \[stored=\d+x\d+\])? (visible|hidden) ",l)
            if m:
                while parents and parents[-1][0]>=indent: parents.pop()
                visible=m[2]=="visible" and all(p[1] for p in parents)
                parents.append((indent,visible,m[1]))
                if visible and m[1]=="FontString" and ".Count [FontString]" in l:
                    v=re.search(r'text="([^"]*)"',l)
                    if v and v[1]: counts.append(v[1])
            elif "[texture]" in l and "spell_shadow_shadowwordpain" in l.lower() and parents and parents[-1][1] and parents[-1][2]=="Texture":
                if re.search(r"rect=\([^)]* [1-9]\d*x[1-9]\d*\)",l): icons+=1
        desired=[] if i%2 else [str(2+(i//2)%5)]
        assert counts==desired and icons==len(desired),f"round {round} {name}: wanted {desired}, got {counts}, icons {icons}"
    print("PREFLIGHT_STRESS_ROUND_PASS",round,"40 final plate roots; 20 visible icons; 20 empty",flush=True)
print("PREFLIGHT_STRESS_PASSED")
