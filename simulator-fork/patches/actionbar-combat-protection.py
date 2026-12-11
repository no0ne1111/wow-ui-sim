#!/usr/bin/env python3
"""Retail simulator combat protection correction, on top of actionbar-form-state.py.

Protection flows from protected frames to their parents and anchor targets,
not from an anchor target to unrelated visual children. IsProtected reports
effective and explicit protection separately. Source contract:
https://warcraft.wiki.gg/wiki/API_ScriptRegion_IsProtected
https://warcraft.wiki.gg/wiki/Secure_Execution_and_Tainting
No taint clearing, handle forgery, security bypass, or addon modifications.
Existing silent protected SetAttribute refusal is preserved.
"""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
expected = "cc483ae0c72d643f5887f74fe564f55afaa381e4"
assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == expected

def edit(path, before, after):
    p = root / path
    source = p.read_text()
    assert source.count(before) == 1, (path, before[:100])
    p.write_text(source.replace(before, after, 1))

helper = "src/lua_api/frame/methods/methods_helpers.rs"
edit(helper, '''pub fn frame_blocks_protected_state(widgets: &WidgetRegistry, id: u64) -> bool {
    frame_is_protected(widgets, id)
        || frame_has_protected_descendant(widgets, id)
        || frame_anchor_references_protected_state(widgets, id)
}''', '''pub fn frame_blocks_protected_state(widgets: &WidgetRegistry, id: u64) -> bool {
    #[cfg(feature = "client-retail")]
    {
        retail_effective_protection(widgets, id)
    }
    #[cfg(not(feature = "client-retail"))]
    {
        frame_is_protected(widgets, id)
            || frame_has_protected_descendant(widgets, id)
            || frame_anchor_references_protected_state(widgets, id)
    }
}

// A frame is implicitly protected when a protected frame depends on its
// geometry/visibility through parenting or an active anchor, recursively.
// Follow dependency edges towards their recipients, not towards the
// protected frame's anchor targets. Keep the direct/leaf paths allocation-free.
#[cfg(feature = "client-retail")]
fn retail_effective_protection(widgets: &WidgetRegistry, id: u64) -> bool {
    let Some(frame) = widgets.get(id) else { return false; };
    if frame.is_protected {
        return true;
    }
    if frame.children.is_empty()
        && widgets.get_anchor_dependents(id).map_or(true, |v| v.is_empty())
    {
        return false;
    }

    let mut pending = vec![id];
    let mut seen = rustc_hash::FxHashSet::default();
    while let Some(current) = pending.pop() {
        if !seen.insert(current) {
            continue;
        }
        let Some(frame) = widgets.get(current) else { continue; };
        if frame.is_protected {
            return true;
        }
        for &child_id in &frame.children {
            if let Some(child) = widgets.get(child_id) {
                if child.parent_id == Some(current) {
                    if child.is_protected { return true; }
                    pending.push(child_id);
                }
            }
        }
        if let Some(dependents) = widgets.get_anchor_dependents(current) {
            for &dependent_id in dependents {
                // The reverse layout index can retain historical entries.
                // Only an active anchor may propagate combat restrictions.
                if let Some(dependent) = widgets.get(dependent_id) {
                    if dependent.anchors.iter().any(|a| a.relative_to_id == Some(current as usize)) {
                        if dependent.is_protected { return true; }
                        pending.push(dependent_id);
                    }
                }
            }
        }
    }
    false
}''')
edit(helper, 'fn frame_is_protected(widgets: &WidgetRegistry, id: u64) -> bool {',
     '#[cfg(not(feature = "client-retail"))]\nfn frame_is_protected(widgets: &WidgetRegistry, id: u64) -> bool {')
edit(helper, 'fn frame_has_protected_descendant(widgets: &WidgetRegistry, id: u64) -> bool {',
     '#[cfg(any(test, not(feature = "client-retail")))]\nfn frame_has_protected_descendant(widgets: &WidgetRegistry, id: u64) -> bool {')
edit(helper, 'fn frame_anchor_references_protected_state(widgets: &WidgetRegistry, id: u64) -> bool {',
     '#[cfg(not(feature = "client-retail"))]\nfn frame_anchor_references_protected_state(widgets: &WidgetRegistry, id: u64) -> bool {')

edit("src/lua_api/frame/methods/misc/secret.rs", '''    let protected = {
        borrow_state(state)?
            .widgets
            .get(id)
            .map(|f| f.is_protected)
            .unwrap_or(false)
    };
    state.push(Val::Bool(protected));
    state.push(Val::Bool(protected));''', '''    let (protected, explicit) = {
        let sim = borrow_state(state)?;
        let explicit = sim.widgets.get(id).is_some_and(|f| f.is_protected);
        #[cfg(feature = "client-retail")]
        let protected =
            super::super::methods_helpers::frame_blocks_protected_state(&sim.widgets, id);
        #[cfg(not(feature = "client-retail"))]
        let protected = explicit;
        (protected, explicit)
    };
    state.push(Val::Bool(protected));
    state.push(Val::Bool(explicit));''')

# This older regression encoded the inverted anchor direction. Preserve its
# original non-Retail expectation; the isolated Retail probe independently
# tests both directions, actual visibility, attributes and secure paging.
test = "tests/protected_frame_enforcement.rs"
edit(test, '    assert_eq!(anchored_width, 80.0);', '''    #[cfg(feature = "client-retail")]
    assert_eq!(anchored_width, 123.0);
    #[cfg(not(feature = "client-retail"))]
    assert_eq!(anchored_width, 80.0);''')
edit(test, '''    assert_eq!(
        blocked,
        "ProtectedActionFrame:SetSize()|ProtectedActionFrame:SetParent()|AnchoredToProtectedFrame:SetWidth()|ProtectedParentFrame:SetHeight()"
    );''', '''    #[cfg(feature = "client-retail")]
    assert_eq!(
        blocked,
        "ProtectedActionFrame:SetSize()|ProtectedActionFrame:SetParent()|ProtectedParentFrame:SetHeight()"
    );
    #[cfg(not(feature = "client-retail"))]
    assert_eq!(
        blocked,
        "ProtectedActionFrame:SetSize()|ProtectedActionFrame:SetParent()|AnchoredToProtectedFrame:SetWidth()|ProtectedParentFrame:SetHeight()"
    );''')
subprocess.run(["git", "-C", str(root), "diff", "--check"], check=True)
