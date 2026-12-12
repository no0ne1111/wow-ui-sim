from pathlib import Path
import re,sys
root=Path(sys.argv[1])
errors=[]
for context in ("public","combat"):
    phase=context+"-refresh"
    lines=(root/("phase-"+phase+".txt")).read_text(errors="replace").splitlines()
    marker=any("REFRESH_INPUT_COMPLETE "+phase in l for l in lines)
    runtime_errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
    for name,want in (("AuraExtendedHelpful",{"2":"spell_holy_powerwordshield","5":"spell_holy_flashheal"}),("AuraExtendedHarmful",{"6":"spell_shadow_shadowwordpain"})):
        start=next((i for i,l in enumerate(lines) if l.startswith(name+" [Frame]") and " visible " in l),None)
        rows=[]
        current=None
        if start is not None:
            for l in lines[start+1:]:
                if not l.startswith(" "):break
                if re.match(r"^    \S.*\[(?:Button|AuraButton)\]",l):
                    if current is not None:rows.append(current)
                    current={"textures":[],"texts":[]} if " visible " in l else None
                elif current is not None:
                    if re.match(r"^        \[texture\]",l):current["textures"].append(l.lower())
                    if re.match(r"^      .* \[FontString\].* visible ",l):
                        m=re.search(r'text="([^"]*)"',l)
                        if m:current["texts"].append(m.group(1))
            if current is not None:rows.append(current)
        found={}
        for row in rows:
            stack=[s for s in row["texts"] if s in want]
            if len(stack)!=1:errors.append((phase,name,"stack mismatch",row));continue
            s=stack[0]
            if s in found:errors.append((phase,name,"duplicate stack",s))
            found[s]=any(want[s] in x for x in row["textures"])
            duration=[re.search(r"^(\d+)s$",t) for t in row["texts"] if t!=s]
            seconds=[int(m.group(1)) for m in duration if m]
            low,high=(57,60) if s=="2" else (42,45)
            if len(seconds)!=1 or not low<=seconds[0]<=high:errors.append((phase,name,"duration",row))
        print(phase,name,"expected",want,"observed",rows,"errors",len(runtime_errors),"marker",marker,flush=True)
        if start is None or not marker or runtime_errors or found!={s:True for s in want}:errors.append((phase,name,"render or execution mismatch"))
print("REFRESH_GATE_FAILURES",errors,flush=True)
assert not errors,errors
