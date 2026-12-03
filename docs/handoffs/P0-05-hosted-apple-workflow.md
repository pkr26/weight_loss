# P0-05 local Apple hosted workflow handoff

The [manual workflow](../../.github/workflows/p0-apple-toolchain.yml) has
read-only checkout, the independently pinned checkout action and the
published Apple image guard. Guard execution precedes the synthetic Swift
host checks and unsigned iOS Simulator app and test-target build.

Independent review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`2bf947eea0590322f1ee3aae5e4c1a1abd888cf1`. Both local build steps passed.
The host suite exercised 46 scenarios and 80,644 assertions. The local
guard rejected the expected hosted image and developer-directory differences
and matched the installed Xcode and four SDKs.
[Independent local results](../../evidence/P0-05-hosted-apple-workflow/local-workflow-verification.json)

The manual workflow is registered on public `main`. The December 3 read
returned no run history. The separate public environment assessment binds the provider's
deployment history, image inventory and successful native job records
after full rollout. It preserves the rejected mixed-rollout candidate,
exact-image inference and anonymous log-access limits. The P1
production CI and app build retain their own scope.
[Public environment assessment](../../evidence/P0-05-public-apple-ci/README.md)

On December 1, authenticated reads found zero registered workflows and the
qualification path returned HTTP 404. The December 3 replay supersedes that
registration observation. D022 requires evidence for the selected CI image,
toolchain availability and compatibility. A run of the registered workflow
would independently observe the exact image and SDKs. Equivalent evidence can
also come from a verifiable execution of the selected environment.
[Registration observation](../../evidence/P0-05-public-apple-ci/replay-2026-12-03.json)
