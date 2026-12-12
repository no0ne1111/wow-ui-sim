from pathlib import Path
import re,sys
root=Path(sys.argv[1])
kind=sys.argv[2]
failures=[]
for context in ("public","combat"):
    for mode in ("seed","refresh","expire","remove","recycle"):
        phase=f"{kind}-{context}-{mode}"
        path=root/("phase-"+phase+".txt")
        if not path.exists():
            failures.append((phase,"missing log"));continue
        lines=path.read_text(errors="replace").splitlines()
        marker=f"NAMEPLATE_RENDER_INPUT_COMPLETE {kind} {context} {mode}" in lines
        errors=[l for l in lines if re.search(r"Lua [Ee]rror:|\[exec-lua\] error:",l)]
        stack1={"seed":"3","refresh":"5","expire":None,"remove":None,"recycle":"6"}[mode]
        expected=[("NativePlateOne",stack1,"spell_shadow_shadowwordpain"),("NativePlateTwo","2","spell_shadow_shadowwordpain")] if kind=="stock" else [
            ("ManagedPlateOneHarmful",stack1,"spell_shadow_shadowwordpain"),("ManagedPlateTwoHarmful","2","spell_shadow_shadowwordpain"),
            ("ManagedPlateOneHelpful",None if mode=="recycle" else "7","spell_holy_flashheal"),("ManagedPlateTwoHelpful","8","spell_holy_powerwordshield")]
        if not marker or errors:
            failures.append((phase,"execution or setup failure",errors[:8]))
        for name,want,icon in expected:
            idx=next((i for i,l in enumerate(lines) if l.startswith(name+" [Frame]") and " visible " in l),None)
            if idx is None:
                failures.append((phase,name,"missing visible root"));continue
            chunk=[]
            for l in lines[idx+1:]:
                if not l.startswith(" "):break
                chunk.append(l)
            # Tree output includes hidden recycled widgets. Track ancestors and
            # require actual visibility for texture and font regions.
            parents=[]
            visible_stacks=[]
            visible_icons=[]
            durations=[]
            cooldowns=[]
            for l in chunk:
                indent=len(l)-len(l.lstrip())
                widget=re.match(r"^\s+.* \[(Frame|Button|AuraButton|Texture|FontString|Cooldown|StatusBar|MaskTexture)\] \((\d+)x(\d+)\)(?: \[stored=\d+x\d+\])? (visible|hidden) ",l)
                if widget:
                    while parents and parents[-1][0]>=indent:parents.pop()
                    visible=widget.group(4)=="visible" and all(p[1] for p in parents)
                    parents.append((indent,visible,widget.group(1)))
                    if visible and widget.group(1)=="FontString":
                        m=re.search(r'text="([^"]*)"',l)
                        if m:
                            val=m.group(1)
                            if val in {"2","3","5","6","7","8"}:visible_stacks.append(val)
                            if re.fullmatch(r"\d+s",val):durations.append(val)
                    if visible and widget.group(1)=="Cooldown":cooldowns.append(l.strip())
                elif "[texture]" in l and icon in l.lower() and parents and parents[-1][1] and parents[-1][2]=="Texture":
                    if re.search(r"rect=\([^)]* [1-9]\d*x[1-9]\d*\)",l):
                        visible_icons.append(l.strip())
            desired=[] if want is None else [want]
            # Native stock roots also include health/level fonts. Fixture levels
            # are 80, health 800, so these do not match test stack digits.
            ok=sorted(visible_stacks)==desired and len(visible_icons)==len(desired)
            if kind=="managed" and want is not None:
                # The exact manual-clock interval is bounded, not wall time.
                lo,hi={"3":(3,6),"5":(42,45),"6":(42,45),"2":(50,60),"7":(50,60),"8":(50,60)}[want]
                nums=[int(t[:-1]) for t in durations]
                ok=ok and len(nums)==1 and lo<=nums[0]<=hi
            if kind=="stock" and want is not None:
                ok=ok and bool(cooldowns)
            print(phase,name,"want",desired,"stacks",visible_stacks,"icons",visible_icons,"durations",durations,"visible_cooldowns",len(cooldowns),"marker",marker,"errors",len(errors),"ok",ok,flush=True)
            if not ok:failures.append((phase,name,"render evidence mismatch"))
print("NAMEPLATE_RENDER_GATE_FAILURES",failures,flush=True)
assert not failures,failures
