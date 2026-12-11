# Retail simulator repair and build tooling

This permanent branch carries generic host-input, native aura, action-form, and Lua-runtime repairs for the GPL-3.0-only WoW UI Sim upstream project (https://github.com/Osso/wow-ui-sim). Preserve the upstream LICENSE and all attribution. The rilua dependency is distributed under its original MIT/Apache-2.0 terms. The corresponding source for any candidate binary is the tagged fork, exact pinned upstream and rilua commits, and the applied patches attached to the candidate release.

Current upstream base: 53710d2f6e4c86ddeb243b3f118b14435841d0ba. Historical repair base: cc483ae0c72d643f5887f74fe564f55afaa381e4. VM: dfb33a0df6e0e3d085c461e1506bec27ac0f642e.

The first workflow run reconstructs the historical repairs, checks or cleanly merges them into the current upstream checkout, and records the actual port. Compilation is fail-closed and requires an explicit compile-request.sha256 matching the two reviewed applied patches. Public builds publish only a candidate simulator binary, checksum and source receipts, not proprietary game assets, addon inputs, saved settings or addon measurements. Native behavior and performance must be independently validated before any candidate is adopted. The protected numeric identity repair is a bounded simulator policy, not a claim of complete WoW secret-key semantics. No taint clearing or weakening of protected access is intended.

The build uses a pinned Rust/Debian image, an externally mounted Cargo target, and a cache keyed to compiler/system dependencies, dependency manifests, lockfile, release configuration, and local dependency sources. Root and patched VM crates are explicitly cleaned before every compile. Cache effectiveness and native compatibility must be measured, not assumed.
