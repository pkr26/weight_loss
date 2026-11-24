# Task Handoff

- Task/package: P0-05-swift-mutation-tool / P0-05.
- Owner: /root, IOS/LEAD. Result: bounded tool investigation; full phase blocked.
- Scope/requirements: host mutation-tool evidence only; zero product requirements,
  native UI cases or runtime security controls verified. No migration.

MutantKit 1.3.2 was downloaded from its official release, checked against the
official artifact SHA-256 before extraction/execution, and returned its exact
version/source commit/SwiftSyntax/schema versions. Its Apache-2.0 license and
immutable source/schema evidence are retained in
`evidence/P0-05-swift-mutation-tool/`. The exact candidate/probe state is in
`config/swift-mutation-tool.json`.

Readiness correctly identified the copied package as host SwiftPM, distinguishing
tool availability from an absent iOS SDK. The actual unmodified `dry-run` then
failed because the selected Command Line Tools environment cannot resolve XCTest.
No mutant ran, and this baseline failure is not a kill. The copied source/config
and full failure evidence remain outside production code. The proposed config
does not retain the generated 50-mutant sampling budget.

The official Muter source at immutable commit
`5c854098e61d1a093ef9c4e53a5ebc6de07b3a32` is additionally evaluated in a versioned
external cache for its documented custom test-command path. Its actual build,
compatibility and any per-mutant results are recorded separately in this evidence
directory; no successful score is predeclared by this handoff. Runtime crashes,
build errors and infrastructure failures must not be silently promoted into
assertion kills to satisfy the user's gate.

The prototype's dependency-free CLI suite exercises real Foundation routing
behavior. Its passing scenarios do not establish iOS/SwiftUI/native accessibility
or mutation acceptance. Keep the whole P0 gate blocked until complete source scope,
all acceptance/reviews, native toolchain and strict >95% mutation evidence pass.
No source/operator exclusions or new clinical rules are authorized here.

Next: inspect the exact tool/probe JSON and logs, use a compatible verified runner
for the frozen pure Swift source if possible, then restore the full native
toolchain for framework/UI/device tests. No global PATH/developer-directory change,
plugin installation, service purchase, deployment or live-data action occurred.
