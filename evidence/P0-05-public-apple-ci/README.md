# Public Apple CI environment evidence

The provider's immutable ARM64 inventory pins image `20261123.0387.2`,
macOS build `26A434`, Xcode `27.2` build `27B52`, the explicit developer
directory and all four Apple SDK versions. The current inventory matches.
[Provider facts](provider-facts.json) · [Original retrieval](retrieval.json)

The first candidate failed independent testing. Its November 27 jobs ran
while the provider was deploying the image. Their labels and an AI-drafted
account report cannot establish the exact assigned image. The old proposal,
code review and RED test remain retained, with the original source records.
[Rejected candidate](rejected-24a7cd6/assessment.json) ·
[Independent RED](rejected-24a7cd6/prior-independent-test.json) ·
[Original job facts](public-job-facts.json)

The replacement uses official provider history recording full deployment
before the successful November 30 native iOS job. The immutable workflow
selects the required developer directory and rejects any Xcode build or iOS
SDK mismatch. Its successful guard and archive steps bind actual native
compilation to those versions. Official deployment observations bracket the
job without a competing rollout. Exact image identity is inferred from
that deployment window and the hosted runner label. The job's ImageVersion
output is unavailable anonymously.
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
Future jobs use the exact image/Xcode guard to detect drift.
[Assessment and limits](assessment.json) ·
[Existing guard](../../config/toolchain.P0-apple-ci.json) ·
[Provider runtime issue](https://github.com/actions/runner-images/issues/14946)

Source bytes remain in the local caches named in the records. Committed
facts retain source URLs and hashes. P0 remains blocked for its remaining
package acceptance and complete fresh mutation gate.
