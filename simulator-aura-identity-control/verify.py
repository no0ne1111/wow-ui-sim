from pathlib import Path
import re,sys
root=Path(sys.argv[1])
expected_red={"public-add":["2","3"],"public-incremental":["2"],"public-full-rebuild":["2"],"combat-add":["2","3"],"combat-incremental":["2","3"],"combat-full-rebuild":["2"]}
expected_green={**expected_red,"combat-incremental":["2"]}
mode=sys.argv[2]
expected=expected_red if mode=="red" else expected_green
failures=[]
for phase,want in expected.items():
    p=root/("phase-"+phase+".txt")
    if not p.exists():
        failures.append((phase,"no log"));continue
    lines=p.read_text(errors="replace").splitlines()
    start=next((i for i,l in enumerate(lines) if l.startswith("AuraExtendedHelpful [Frame]") and " visible " in l),None)
    stacks=[]
    errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
    marker=any("IDENTITY_INPUT_COMPLETE "+phase in l for l in lines)
    if start is not None:
        for l in lines[start+1:]:
            if not l.startswith(" "):break
            if re.match(r"^      .* \[FontString\].* visible ",l):
                m=re.search(r'text="([23])"',l)
                if m:stacks.append(m.group(1))
    print(phase,"expected",want,"observed",sorted(stacks),"errors",len(errors),"marker",marker,flush=True)
    if start is None or sorted(stacks)!=want or errors or not marker:
        failures.append(phase)
print("IDENTITY_"+mode.upper()+"_FAILURES",failures)
assert not failures,failures
