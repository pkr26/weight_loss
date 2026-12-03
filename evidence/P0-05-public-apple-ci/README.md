# Public Apple CI environment evidence

The project's manual qualification run on December 3 directly observed image
`20261123.0387.2` and passed all eight hosted Doctor probes. It passed 46
synthetic Swift host scenarios with 80,644 assertions and built the unsigned
iOS Simulator app and UI test target. The run used `main` at `cc08117` and
did not execute UI tests. The public-source replay below remains supporting
evidence. [Project run](https://github.com/pkr26/weight_loss/actions/runs/47099035302)
· [Run receipt](project-hosted-run-47099035302.json)

The provider's commit-pinned ARM64 inventory identifies image `20261123.0387.2`,
macOS build `26A434`, Xcode `27.2` build `27B52`, the explicit developer
directory and all four Apple SDK versions. The provider release inventory
matches by SHA-256.
[Provider facts](provider-facts.json) · [Original retrieval](retrieval.json)

The first candidate failed independent testing. Its November 27 jobs ran
while the provider was deploying the image. Their labels and an AI-drafted
account report cannot establish the exact assigned image. The old proposal,
code review and RED test remain retained, with the original source records.
[Rejected candidate](rejected-24a7cd6/assessment.json) ·
[Independent RED](rejected-24a7cd6/prior-independent-test.json) ·
[Original job facts](public-job-facts.json)

The replacement uses all nine published rollout observations from full
deployment on November 28 through December 2. Both successful native jobs ran
during that window. The pinned iOS workflow selects the required developer
directory and checks the exact Xcode build and iOS SDK outputs. The build also
checks the archive and export command exits. The deployment badge reports
`20261123.0387` and the provider inventory ties that label to image
`20261123.0387.2`. The pinned image assignment is inferred from those records
and the runner label. The setup log endpoint returned HTTP 403 anonymously.
[Post-deployment facts](post-deployment-facts.json) ·
[Additional retrieval](post-deployment-retrieval.json) ·
[Successful iOS job](https://github.com/DruHustle/pasofi/actions/runs/46484286973/job/142081351430)

A second successful native macOS job selected the same Xcode directory.
Its public release artifact's build metadata corroborates Xcode build
`27B52` and host build `26A434`. The ZIP matches the GitHub-advertised
SHA-256. This digest is not an independently verified publisher signature,
and the artifact alone cannot distinguish image versions sharing those
builds. Downloaded code and binaries were inspected without execution.
[Corroborating macOS job](https://github.com/michalkos/pairpane/actions/runs/46741722181/job/142980398198)

The assessment covers P0 environment availability and native compatibility.
This project's hosted application build remains due at P1-06. Watch SDK
availability is inventory evidence. Watch runtime execution, physical-device
checks and known provider runtime limitations retain their owning gates.
Future project jobs use the exact image and Xcode guard to detect drift. The
December 3 replay observed the registration before the project run. The
original [December 2 verification](verification.json) also predates that run.
[Assessment and limits](assessment.json) ·
[Existing guard](../../config/toolchain.P0-apple-ci.json) ·
[Provider runtime issue](https://github.com/actions/runner-images/issues/14946)

The original retrieval records describe scratch paths on the reference Mac.
Those caches are absent from this checkout. Use the retained source URLs and
digests to replay the pinned sources. GitHub REST and HTML responses can change
between requests. Compare stable job, step, release and rollout fields in those
responses. The [December 3 replay](replay-2026-12-03.json) records the checks and
identifies the added rollout observations. P0 remains blocked for its remaining
package acceptance and complete fresh mutation gate.
