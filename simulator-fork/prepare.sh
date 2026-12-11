#!/usr/bin/env bash
# Port previously pinned host repairs onto the current upstream without
# silently changing context-free patch offsets. Abort on any conflict.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
historical="$root/historical"
latest="$root/upstream"
vm="$root/vm"
patches="$root/simulator-fork/patches"
logs="$root/fork-logs"
mkdir -p "$logs"
test "$(git -C "$historical" rev-parse HEAD)" = cc483ae0c72d643f5887f74fe564f55afaa381e4
test "$(git -C "$latest" rev-parse HEAD)" = 53710d2f6e4c86ddeb243b3f118b14435841d0ba
test "$(git -C "$vm" rev-parse HEAD)" = dfb33a0df6e0e3d085c461e1506bec27ac0f642e
for dir in "$historical" "$latest" "$vm"; do
  test -z "$(git -C "$dir" status --porcelain)"
done
# This manifest records the exact verified original repair inputs.
while read -r sha name; do
  test "$(git hash-object "$patches/$name")" = "$sha"
done < simulator-fork/patch-blobs.txt
python3 "$patches/actionbar-form-state.py" "$historical"
python3 "$patches/actionbar-combat-protection.py" "$historical"
python3 "$patches/nameplate-fixture.py" "$historical"
for patch in "$patches"/0[1-4]-*.patch; do
  git -C "$historical" apply --unidiff-zero --check "$patch"
  git -C "$historical" apply --unidiff-zero "$patch"
done
git -C "$historical" diff --check HEAD
git -C "$historical" diff --binary --full-index HEAD > "$logs/historical.patch"
test -s "$logs/historical.patch"
# First try ordinary context application. For changed surroundings, use
# Git's original blob-based three-way merge. Never force a conflict.
if git -C "$latest" apply --check "$logs/historical.patch" > "$logs/context-check.txt" 2>&1; then
  git -C "$latest" apply "$logs/historical.patch"
  echo 'PORT_MODE=exact-context' | tee "$logs/port-mode.txt"
else
  cat "$logs/context-check.txt"
  git -C "$latest" fetch --no-tags --update-shallow "$historical" HEAD
  echo 'PORT_MODE=three-way-review-required' | tee "$logs/port-mode.txt"
  git -C "$latest" apply --3way "$logs/historical.patch" 2>&1 | tee "$logs/three-way.txt"
fi
test -z "$(git -C "$latest" diff --name-only --diff-filter=U)"
git -C "$latest" diff --check HEAD
git -C "$latest" diff --binary --full-index HEAD > "$logs/ported.patch"
git -C "$latest" diff --stat HEAD | tee "$logs/port-stat.txt"
test -s "$logs/ported.patch"
python3 "$patches/nameplate-secret-subtraction.py" "$vm"
git -C "$vm" apply --check "$patches/05-aura-key-identity.patch"
git -C "$vm" apply "$patches/05-aura-key-identity.patch"
git -C "$vm" diff --check HEAD
git -C "$vm" diff --binary --full-index HEAD > "$logs/vm.patch"
git -C "$vm" diff --stat HEAD | tee "$logs/vm-stat.txt"
test -s "$logs/vm.patch"
# Confirm that the latest code still uses the reviewed VM revision and the
# same retail profile. Keep the candidate binary isolated from validation.
grep -Fq 'rev = "dfb33a0df6e0e3d085c461e1506bec27ac0f642e"' "$latest/Cargo.toml"
for api in SetActionBarFormState SetNameplateFixtureUnit BindNameplateFixtureFrame RemoveNameplateFixtureUnit SetNameplateFixtureAura RemoveNameplateFixtureAura; do
  grep -Fq "\"$api\"" "$latest/src/lua_api/globals/admin.rs"
done
(
  cd "$logs"
  sha256sum ported.patch vm.patch
) | tee "$logs/compile-inputs.sha256"
echo PORT_PREFLIGHT_OK
