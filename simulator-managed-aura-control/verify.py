"""Read the host's rendered frame-tree evidence, not protected addon values."""
import re
import sys
import json
from pathlib import Path
root=Path(sys.argv[1])
expected=json.loads(Path(sys.argv[2]).read_text())
failures=[]
# Icon mapping for the chosen fixture spells, from the successful stock checks.
textures={"2":"spell_holy_powerwordshield","3":"spell_holy_flashheal","4":"spell_shadow_shadowwordpain","5":"spell_holy_flashheal","6":"spell_shadow_shadowwordpain"}
def parse_tree(lines, name):
    start=next((i for i,l in enumerate(lines) if l.startswith(name+" [Frame]") and " visible " in l),None)
    if start is None: return None
    tree=[]
    for l in lines[start+1:]:
        if not l.startswith(" "): break
        tree.append(l)
    visible=[]
    current=None
    for l in tree:
        if re.match(r"^    \S.*\[(?:Button|AuraButton)\]",l):
            if current is not None: visible.append(current)
            current={"textures":[],"texts":[]} if " visible " in l else None
        elif current is not None:
            if re.match(r"^      .* \[Texture\].* visible ",l):
                current["textures"].append(l)
            elif re.match(r"^        \[texture\]",l):
                current["textures"].append(l.strip())
            elif re.match(r"^      .* \[FontString\].* visible ",l):
                m=re.search(r'text="([^"]*)"',l)
                if m: current["texts"].append(m.group(1))
    if current is not None: visible.append(current)
    return visible
for phase,expect in expected.items():
    path=root/("phase-"+phase+".txt")
    if not path.exists():
        failures.append((phase,"missing log"))
        continue
    lines=path.read_text(errors="replace").splitlines()
    errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
    marker=any("MANAGED_AURA_INPUT_COMPLETE "+phase in l for l in lines)
    if errors or not marker:
        failures.append((phase,"runtime error or missing marker"))
    for label,key in [("AuraExtendedHelpful","help"),("AuraExtendedHarmful","harm")]:
        buttons=parse_tree(lines,label)
        want=expect[key]
        print(phase,key,"expected_stacks",want,"visible_buttons",buttons,"errors",len(errors),"marker",marker,flush=True)
        if buttons is None:
            failures.append((phase,key,"missing root tree"))
            continue
        if len(buttons)!=len(want):
            failures.append((phase,key,"visible button count"))
            continue
        seen=[]
        for button in buttons:
            stack=[s for s in button["texts"] if s in textures]
            if len(stack)!=1:
                failures.append((phase,key,"stack missing or ambiguous"))
                continue
            s=stack[0]
            seen.append(s)
            if not any(textures[s] in x.lower() for x in button["textures"]):
                failures.append((phase,key,"incorrect icon"))
            # Duration text must be visible, nonempty and distinct from the known stack.
            duration=[v for v in button["texts"] if v != s and v.strip()]
            if len(duration)!=1:
                failures.append((phase,key,"duration text absent or ambiguous"))
            else:
                value=re.search(r"\d+",duration[0])
                # Manual time: 30s initial, after 1.92s extra elapsed expect 27-29s.
                if not value or not (27<=int(value.group())<=29 if expect["elapsed"] else 28<=int(value.group())<=30):
                    failures.append((phase,key,"unexpected duration "+duration[0]))
        if sorted(seen)!=want: failures.append((phase,key,"stack set mismatch"))
print("MANAGED_AURA_GATE_FAILURES",failures,flush=True)
assert not failures,failures
