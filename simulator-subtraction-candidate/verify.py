"""Host-side visual tree observation only. No secret unwrap or addon UI edits."""
import re
from pathlib import Path
import sys
root=Path(sys.argv[1])
failed=[]
for log in sorted(root.glob("phase-*.txt")):
    phase=log.stem.removeprefix("phase-")
    lines=log.read_text(errors="replace").splitlines()
    # Restrict to actual stock BuffFrame tree. Ignore startup diagnostics.
    start=next((i for i,l in enumerate(lines) if re.search(r"^BuffFrame \[Frame\].* visible .*@Blizzard_BuffFrame",l)),None)
    if start is None:
        failed.append((phase,"missing native BuffFrame tree"))
        continue
    tree=[]
    for l in lines[start+1:]:
        if not l.startswith(" "): break
        tree.append(l)
    visible=[]
    in_button=False
    item={}
    for l in tree:
        if re.match(r"^    .*\[Button\]",l):
            if in_button: visible.append(item)
            in_button=" visible " in l and "@Blizzard_BuffFrame" in l
            item={}
        elif in_button:
            if re.match(r"^      \.Icon \[Texture\].* visible ",l): item["icon_visible"]=True
            if re.match(r"^        \[texture\]",l) and item.get("icon_visible") and "icon" not in item:
                item["icon"]=l.strip()
            if re.match(r"^      \.Count \[FontString\].* visible ",l):
                m=re.search(r'text="([^"]*)"',l)
                item["stack"]=m.group(1) if m else "unavailable"
    if in_button: visible.append(item)
    # Exclude non-aura toggle buttons; retain native icon-bearing aura buttons.
    visible=[x for x in visible if x.get("icon_visible")]
    want=2 if phase.endswith("two-add") else 0 if phase.endswith("full-remove") or (phase.endswith("incremental-remove") and "two-" not in phase) else 1
    errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
    marker=any("CANDIDATE_INPUT_COMPLETE "+phase in l for l in lines)
    stacks=sorted(x.get("stack","missing") for x in visible)
    expected_stacks=["2","3"] if want==2 else ["2"] if "two-incremental-remove" in phase else ["3"] if want==1 else []
    # In a secret context the dump may redact displayed values; report that as unverified, not success.
    print(f"{phase}: expected={want} observed={len(visible)} stacks={stacks} errors={len(errors)} marker={marker} icons={visible}")
    if not marker or errors or len(visible)!=want or stacks!=expected_stacks:
        failed.append((phase,"marker, error, visible count, or rendered stack mismatch"))
    if want and any("Spell_Holy_FlashHeal".lower() not in x.get("icon","").lower() for x in visible if x.get("stack")=="3"):
        failed.append((phase,"expected original Flash Heal texture absent"))
print("NATIVE_GATE_FAILURES",failed)
assert len(list(root.glob("phase-*.txt")))==10,"missing phase log"
assert not failed,failed
