#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
logs="$root/fork-logs"
target="$RUNNER_TEMP/simulator-target"
cargo="$RUNNER_TEMP/simulator-cargo"
out="$RUNNER_TEMP/simulator-release"
mkdir -p "$target" "$cargo" "$out"
# Do not create a large source-containing Docker layer or a second target.
# Only the small toolchain image is built; Cargo writes directly to the host.
cp upstream/.cargo/config.ci.toml upstream/.cargo/config.toml
docker run --rm --entrypoint /bin/bash \
  -v "$root/upstream:/build" \
  -v "$root/fork-logs:/repair:ro" \
  -v "$target:/build/target" -v "$cargo:/cargo-cache" -v "$out:/output" \
  -e CARGO_HOME=/cargo-cache simulator-build-env -ec '
    set -euo pipefail
    cd /build
    export PATH="/usr/local/cargo/bin:$PATH"
    git config --global --add safe.directory /build
    rustc -vV; cargo -V
    df -h /build/target
    cargo fetch --locked
    set -- "$CARGO_HOME"/git/checkouts/rilua-*/dfb33a0
    test "$#" -eq 1
    test "$(git -C "$1" rev-parse HEAD)" = dfb33a0df6e0e3d085c461e1506bec27ac0f642e
    git -C "$1" reset --hard dfb33a0df6e0e3d085c461e1506bec27ac0f642e
    git -C "$1" clean -fd
    git -C "$1" apply --check /repair/vm.patch
    git -C "$1" apply /repair/vm.patch
    git -C "$1" diff --check
    cargo clean -p rilua --release
    cargo clean -p wow-ui-sim --release
    cargo build --release --bin wow-sim --no-default-features --features client-retail,gui,tools --locked --verbose
    cp target/release/wow-sim /output/wow-sim
    strip /output/wow-sim
    /output/wow-sim --version
    cargo clean -p wow-ui-sim --release
    df -h /build/target
  ' 2>&1 | tee "$logs/compile.txt"
sudo chown -R "$(id -u):$(id -g)" "$target" "$cargo" "$out" upstream
test -s "$out/wow-sim"
du -sh "$target" "$cargo" | tee "$logs/cache-size.txt"
(
  cd "$out"
  sha256sum wow-sim > wow-sim.sha256
  printf '%s\n' 'upstream=53710d2f6e4c86ddeb243b3f118b14435841d0ba' 'rilua=dfb33a0df6e0e3d085c461e1506bec27ac0f642e' "fork_revision=$GITHUB_SHA" 'profile=release;features=client-retail,gui,tools' 'native_validation=pending' > build-receipt.txt
  cat "$logs/compile-inputs.sha256" >> build-receipt.txt
)
