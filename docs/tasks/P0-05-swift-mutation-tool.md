# Task Brief

- Task/work package: P0-05-swift-mutation-tool / P0-05.
- Owner: /root, IOS/LEAD; independent reviewer assigned after tool evidence exists.
- Dependencies: Swift 6.4 CLI, verified synthetic P0-06 navigation package, P0
  toolchain/mutation requirements D022/D033. No P1 feature work is authorized.
- Owned paths: `config/swift-mutation-tool.json`, this brief, corresponding handoff
  and `evidence/P0-05-swift-mutation-tool/`; versioned cache outside the repository.
  Coordinate any prototype configuration with its owner; do not edit that code.

Evaluate an exact official Swift mutation tool for the host-runnable navigation
state package. Verify source/version/checksum/license and actual command support
before invoking it. Tool availability is separate from the absent iOS SDK; do not
assert that host Swift mutation is impossible merely because iOS cannot build.

Acceptance: a reproducible version/compatibility probe and, if supported, a complete
mutation run against a copied synthetic package with unchanged passing baselines,
explicit source/operator scope and honest invalid/timeout/infrastructure counts.
Strictly more than 95% is required; unknown or unexercised mutants never become
kills. A failed tool/compatibility run remains evidence of that exact blocker.

No live data, network provider, credential, global installation, paid service,
clinical policy or production change. UI/native/device/mutation acceptance remains
open until its own actual checks run. No store/API migration exists.
