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

The December 3 authorized workflow run on public `main` passed. The runner
setup and Doctor both reported image `20261123.0387.2`. All eight Doctor probes
and 46 synthetic host scenarios passed. The job built the unsigned iOS
Simulator app and UI test target with `build-for-testing` on `cc08117`.
[Hosted job](https://github.com/pkr26/weight_loss/actions/runs/47099035302/job/144227618840)
· [Run receipt](../../evidence/P0-05-public-apple-ci/project-hosted-run-47099035302.json)

Independent code review and testing were green on evidence revision `3b3b61f`.
Both reproduced the exact hosted log, pinned guard and source binding.
[Code review](../../evidence/P0-05-public-apple-ci/independent-review.json)
· [Independent test](../../evidence/P0-05-public-apple-ci/independent-test.json)

The separate public environment assessment binds the provider's
deployment history, image inventory and successful native job records
after full rollout. It preserves the rejected mixed-rollout candidate,
exact-image inference and anonymous log-access limits. The P1
production CI and app build retain their own scope.
[Public environment assessment](../../evidence/P0-05-public-apple-ci/README.md)

On December 1, authenticated reads found zero registered workflows and the
qualification path returned HTTP 404. A December 3 read found the registered
workflow before its first execution. The qualification run covers the P0
development environment and build. Simulator UI execution, mutation acceptance
and the P1-06 production CI checks remain in their owning packages.
[Registration observation](../../evidence/P0-05-public-apple-ci/replay-2026-12-03.json)
