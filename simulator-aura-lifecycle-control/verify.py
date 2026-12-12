from pathlib import Path
import re,sys
root=Path(sys.argv[1])
failed=[]
def stacks(lines,name):
    start=next((i for i,l in enumerate(lines) if l.startswith(name+" [Frame]") and " visible " in l),None)
    if start is None:return None
    vals=[]
    for l in lines[start+1:]:
        if not l.startswith(" "):break
        if re.match(r"^      .* \[FontString\].* visible ",l):
            m=re.search(r'text="([234])"',l)
            if m:vals.append(m.group(1))
    return sorted(vals)
# A baseline diagnostic, not a lifecycle acceptance gate. Report stale
# expiration independently from security errors and setup failures.
for context in ("public","combat"):
    for mode in ("before-expiry","after-expiry","permanent","tainted-container"):
        phase=context+"-"+mode
        p=root/("phase-"+phase+".txt")
        if not p.exists():
            failed.append((phase,"missing log"));continue
        lines=p.read_text(errors="replace").splitlines()
        marker=any("LIFECYCLE_INPUT_COMPLETE "+phase in l for l in lines)
        errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
        helpful=stacks(lines,"AuraExtendedHelpful")
        harmful=stacks(lines,"AuraExtendedHarmful")
        desired=(["2"],[]) if mode=="after-expiry" else (["2","3"],["4"])
        good=marker and not errors and (helpful,harmful)==desired
        print(phase,"desired",desired,"observed",(helpful,harmful),"errors",len(errors),"marker",marker,"acceptance",good,flush=True)
        if not good: failed.append((phase,"lifecycle acceptance not met"))
cap=(root/"capabilities.txt").read_text(errors="replace")
for line in cap.splitlines():
    if line.startswith("CAP_") or line.startswith("CAPABILITY_INPUT_COMPLETE"):
        print(line,flush=True)
assert "CAPABILITY_INPUT_COMPLETE" in cap,"capability probe failed before completion"
assert not re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",cap),"capability probe had Lua errors"
print("LIFECYCLE_BASELINE_FAILURES",failed,flush=True)
assert not failed,failed
