# Public Apple CI environment evidence

The provider's current deployment badge identifies the pinned ARM64
image. Its current and immutable inventories match, including Xcode
27.2 build 27B52, its explicit developer directory and all four Apple
SDK versions. The release API identifies the normal published image,
and the release asset matches its advertised SHA-256.
[Provider facts](provider-facts.json) · [Retrieval records](retrieval.json) ·
[Provider inventory](https://github.com/actions/runner-images/blob/47e4e47888c992309cee867799c417dbb89598f6/images/macos/xcode-27-arm64-Readme.md) ·
[Deployment state](https://gist.githubusercontent.com/hosted-runners-images-bot/79267492faab096d04cdd25ce7014cec/raw/78106e89ef288fd11c2be5a7823cc47cdae3941f/xcode-27-arm64.json)

Official job metadata records successful native ARM64 iOS and Catalyst
jobs on the selected label. The immutable workflow selects Xcode 27.2
and builds, boots and installs an iOS app. Successful assertion steps
run an immutable parser that requires application start/end markers
and expected console rows. The launch command tolerates a nonzero exit.
The report published under the run actor's account supplies the
per-job image and runtime build. It identifies an AI assistant as
drafting and posting on the account owner's behalf.
Anonymous access to the raw job log returned HTTP 403.
[Job facts and attribution](public-job-facts.json) ·
[Hosted iOS job](https://github.com/TheCodeTraveler/maui-navigatedto-before-loaded-repro/actions/runs/45938619727/job/140307518597) ·
[Immutable workflow](https://github.com/TheCodeTraveler/maui-navigatedto-before-loaded-repro/blob/f3ee72d22186c1e124eac7358026c9bc3add7893/.github/workflows/repro.yml) ·
[Account-published report](https://github.com/dotnet/maui/issues/40686) ·
[Assertion parser](https://github.com/TheCodeTraveler/maui-navigatedto-before-loaded-repro/blob/f3ee72d22186c1e124eac7358026c9bc3add7893/ci/assert-results.py)

The proposed qualification covers P0 CI environment availability and
compatibility. The project's own hosted application build remains
pending at P1-06. Watch runtime execution, physical-device checks and
the provider's recorded 27.0 simulator limitations keep their existing
scope. Future jobs use the exact image/Xcode guard to detect drift.
[Assessment and limits](assessment.json) · [Existing guard](../../config/toolchain.P0-apple-ci.json) ·
[Provider runtime issue](https://github.com/actions/runner-images/issues/14946)

The complete downloaded inputs remain in the private local cache
identified by the assessment, with original URLs and response hashes
in the retrieval record. The committed facts preserve the source and
attribution boundaries.
