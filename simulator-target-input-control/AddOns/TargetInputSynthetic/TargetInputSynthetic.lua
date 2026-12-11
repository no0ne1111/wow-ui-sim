-- Deliberately addon-origin caller; no private addon source.
TargetInputSynthetic={}
function TargetInputSynthetic.Select(token)
    TargetUnit(token)
end
function TargetInputSynthetic.Focus(token)
    FocusUnit(token)
end
function TargetInputSynthetic.Mark(token,icon)
    SetRaidTarget(token,icon)
end
