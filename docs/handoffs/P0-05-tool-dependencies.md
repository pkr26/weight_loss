# Task Handoff: P0-05 dependency candidates

## Identity and result

- Task/work package: P0-05-tool-dependencies / P0-05.
- Owner: `/root/contract_baseline`, IOS/BACKEND engineering. Root assigns independent review.
- Result: verified dependency-candidate evidence prepared; full P0-05 and the phase barrier remain open. Canonical state lives in the backlog.
- Date: November 14, 2026, America/Phoenix; retrieval timestamps are UTC.
- Baseline: `evidence/P0-execution/baseline.json`. No Git commit/app/backend build exists.
- Requirements/controls verified: prerequisite tool observations only; no product requirement or runtime security control.

## Changes

Added [dependency candidates](../../config/dependency-candidates.json) and this task's evidence packet. The actual [toolchain configuration](../../config/toolchain.json), global PATH/developer-directory selection, root Python implementation, shared contracts and later-phase states were not changed.

Official maintainer release metadata resolves XcodeGen 2.46.0, SwiftLint 0.65.1, SwiftFormat 0.64.7 and Deno 2.9.8 to exact source commits and macOS release asset SHA-256 digests. Four artifacts were downloaded into versioned `Library/Caches/weight-loss-dev-tools/<tool>/<version>/` paths under the current user's home, verified against the official release digest **before execution**, and successfully returned their exact versions. Full binary paths, architecture, actual archive/binary hashes, commands and outputs are in [artifact verification](../../evidence/P0-05-tool-dependencies/artifact-verification.json). The binaries remain outside the repository and were not added to PATH. Sources: [XcodeGen release](https://github.com/yonaskolb/XcodeGen/releases/tag/2.46.0), [SwiftLint release](https://github.com/realm/SwiftLint/releases/tag/0.65.1), [SwiftFormat release](https://github.com/nicklockwood/SwiftFormat/releases/tag/0.64.7), [Deno release](https://github.com/denoland/deno/releases/tag/v2.9.8).

The exact Supabase Swift 2.55.6 graph resolved in an isolated external SwiftPM probe with eight pinned packages. Its immutable manifest declares Swift tools 6.1, iOS 16 and watchOS 9, which fit the planned iOS 18/watchOS 11 and observed compiler 6.4 at the manifest level. No native compilation or runtime compatibility follows from that comparison. The actual resolved graph, top-level licenses/notices and privacy-manifest declarations were retained; the opt-in OpenTelemetry trait was not enabled/resolved. Sources: [SDK release](https://github.com/supabase/supabase-swift/releases/tag/v2.55.6), [exact package manifest](https://github.com/supabase/supabase-swift/blob/63fa5a8c650fad12a14543186024bd3214a65d9c/Package.swift).

Installed Supabase CLI 2.118.0 was observed and left unchanged. The official [3.1.0 release](https://github.com/supabase/cli/releases/tag/v3.1.0) is recorded as a stable candidate, with its macOS asset digest, and is **not** an approved or tested major-version replacement. Docker/Edge/database compatibility remains unverified.

The [CI packet](../../evidence/P0-05-tool-dependencies/ci-source-evidence.json) resolves official action tags to immutable source commits: `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1`, `denoland/setup-deno@22d081ff2d3a40755e97629de92e3bcbfa7cf2ed`, and `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9`. Their checked action manifests use Node 24. No workflow was run. The inspected macOS 26 image source lists Xcode 26.x and does not establish the historical Xcode 27.1 match. Standard hosted tools update weekly; immutable action source commits do not freeze that VM. An actual runner image/build/Xcode/SDK guard and successful CI bootstrap remain necessary. See [GitHub's runner documentation](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners).

## Verification evidence

| Command/review | Environment/fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| Official release/API/source retrieval and SHA-256 verification | Maintainer GitHub sources; local macOS 27 arm64; versioned user cache | Four downloaded artifact digests match official metadata; exact version commands return exit 0 | `artifact-verification.json`, `selected-release-metadata.json`, `release-selection.json` |
| `swiftformat --lint --swift-version 6 <synthetic Swift file>` | One non-health actor fixture outside repository | Exit 0; 0/1 files require formatting | `compatibility-smoke.json` |
| `swiftlint lint --strict --quiet <synthetic Swift file>` | Same external fixture | Default toolchain discovery fails; documented process-local override succeeds, exit 0 | `compatibility-smoke.json` |
| `deno check <smoke.ts>` and `deno test --no-prompt <smoke.ts>` | Synthetic arithmetic fixture only; no network/provider data | Exit 0; one test passes | `compatibility-smoke.json` |
| `swift package --package-path <external probe> resolve` | Exact SDK 2.55.6, Swift 6.4; iOS 18/watchOS 11 declarations in probe | Exit 0; eight exact versions/revisions resolved | `spm-resolution.txt`, `supabase-swift.resolved.json`, `resolution-probe-Package.swift.txt` |
| License and privacy source inventory | Exact main-tool commits and resolved SDK checkouts | Nine primary tool/action MIT licenses retained; eight SDK graph top-level license/notice inventories and seven privacy declarations recorded | `license-evidence.json`, `resolved-sdk-license-inventory.json`, `resolved-sdk-privacy-manifest-inventory.json` |
| `python3 scripts/validate_plan.py` | Current documentary workspace | Structural plan validation passes | `plan-validation.txt` |

All evidence filenames in this table are relative to `evidence/P0-05-tool-dependencies/`. These checks are developer-tool evaluation and SDK resolution only. They do not test app or backend behavior. No new repository executable source is introduced by this subtask; root retains ownership of the phase implementation/mutation gate.

The successful SwiftLint command uses only this subprocess environment addition:

```text
XCODE_DEFAULT_TOOLCHAIN_OVERRIDE=/Library/Developer/CommandLineTools
```

The initial SourceKit discovery error is retained alongside the successful retry. This is the tool's [documented override](https://github.com/realm/SwiftLint/blob/6aba03e3d8302b33f106e0f922210f35ca4b52cf/README.md#working-with-multiple-swift-versions); it neither installs Xcode nor changes `xcode-select` globally.

## Remaining risks and blockers

- Full Xcode, iOS/watch SDKs, simulator/runtime and real-device compatibility remain unavailable; no native generation/build/UI/device result is claimed.
- This is a candidate packet, not a selected complete lock or clean integrated repository bootstrap. Root may use its exact references later after appropriate compatibility review.
- Release checksum matching establishes consistency with retrieved official metadata; it does not independently attest a signed/reproducible upstream build or establish absence of vulnerabilities.
- Primary MIT and resolved graph licenses/notices were inspected. Bundled C/Rust/npm binary dependencies, SDK network behavior, privacy manifests in the final archive, transitive licenses, vulnerability findings and a full SBOM still need review. Source privacy declarations do not prove runtime behavior or compliance.
- Immutable action commits are known; a compatible immutable/equivalently guarded runner image and actual successful CI run are not. No paid/custom runner image was provisioned.
- Docker engine/PostgreSQL/Supabase backend image digests and actual migration/RLS/Edge tests remain open. The latest CLI major version is not silently adopted.
- Minimum iOS 18/watchOS 11, small-screen, AI unsupported/supported and paired physical Watch testing still require the named O008/O011 coverage. P0-06 source-order/native/user/accessibility evidence is separate and remains open.

## Integration and recovery

No database/API/store migration, production account or deployment occurred. Retain exact source versions/hashes in the candidate packet. Cache removal is reversible; subsequent downloads must verify the recorded official digest before execution. Do not replace root's PATH probes or absent native toolchain with the fact that cached standalone binaries run.

## Next task

Independent review of this packet and the exact remaining P0-05/P0-06 criteria. Full toolchain selection and native/CI/bootstrap proof must pass, alongside root's actual phase tests and mutation score strictly above 95%, before P1 can begin under the user's phase order.
