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

The workflow is committed locally and its hosted execution remains
pending. The separate public environment assessment binds the provider's
deployment history, image inventory and successful native job records
after full rollout. It preserves the rejected mixed-rollout candidate,
exact-image inference and anonymous log-access limits. The P1
production CI and app build retain their own scope.
[Public environment assessment](../../evidence/P0-05-public-apple-ci/README.md)

December 1 authenticated reads by the lead and `/root/p0_audit` confirmed
that Actions is enabled, the remote has zero registered workflows, and
the qualification path returns HTTP 404 on the default branch `main`.
This proof method needs an authorized remote workflow and an actual job
result. D022 requires evidence for the selected CI environment's exact
image, toolchain availability and compatibility. Evidence from another
verifiable execution of that exact environment can satisfy the same
requirement. Missing push authentication leaves local P0 work available.
