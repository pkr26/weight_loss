# P0-05 confirmed native campaign preflight

Independent code review and independent testing passed on exact
revision `20575840daedb99fd160d3f7749888261ead332a`. The pinned MutantKit
planner reproduced all 67 previously sealed mutation points with zero
skips. The plan's full configuration digest changed when assertion
retesting was enabled. The planning digest can remain unchanged.
[Independent review](../../evidence/P0-05-native-confirmed-campaign/independent-review.json)
· [Independent testing](../../evidence/P0-05-native-confirmed-campaign/independent-test.json)

The offline replay captured the closed 29-method XCTest result, 264
result files, and all 29 files in the pre-test product clone. It
verified 22 frozen files against their recorded Git tree and derived
the roster directly from the frozen test source. All 46 independent
negative controls rejected without publishing. The final capture uses
the immutable Git template and tool pin. It also checks the full plan
replay, named simulator, SDK, source paths and terminal markers.
[Task](../tasks/P0-05-native-confirmed-campaign.md)
· [Launch and capture](../tasks/P0-05-native-campaign.md)

Earlier variants selected profiled binaries or accepted stale and
disagreeing configuration, roster or local pin files. The retained
red verdicts document each correction.
[First review](../../evidence/P0-05-native-confirmed-campaign/initial-review.json)
· [First test](../../evidence/P0-05-native-confirmed-campaign/initial-test.json)
· [Second review](../../evidence/P0-05-native-confirmed-campaign/second-review.json)
· [Second test](../../evidence/P0-05-native-confirmed-campaign/second-test.json)
· [Third review](../../evidence/P0-05-native-confirmed-campaign/third-review.json)
· [Third test](../../evidence/P0-05-native-confirmed-campaign/third-test.json)

The independent stock run passed all 29 methods on the same native
tree. It matched all five installed and built binary hashes before
and after testing and removed its owned simulator.
[Stock receipt](../../evidence/P0-05-native-confirmed-campaign/live-start/independent-confirmed-stock.json)
· [Raw summary](../../evidence/P0-05-native-confirmed-campaign/live-start/raw-summary.json)
· [Raw method list](../../evidence/P0-05-native-confirmed-campaign/live-start/raw-tests.json)

The started engine passed the host guard and launched at 13:50 MST
on December 1 on two owned simulator slots. Its fresh configuration
verified all 67 planned points with zero skips and enabled assertion
retesting. The launch receipt records the initial engine baseline stage.
[Live launch prefix](../../evidence/P0-05-native-confirmed-campaign/live-start/engine-launch.log)
· [Fresh plan inventory](../../evidence/P0-05-native-confirmed-campaign/live-start/inventory.json)
· [Verified plan](../../evidence/P0-05-native-confirmed-campaign/live-start/plan-verification.json)

The engine passed its baseline and began uncached per-test coverage.
At 14:16 MST the approved capture retained all 29 named passes,
254 raw result files and 29 pristine product files. The independent
audit re-exported both XCTest inventories byte for byte and rehashed
the capture and all 22 frozen source blobs. The captured product
digest is available for comparison after the engine seals.
[Coverage start](../../evidence/P0-05-native-confirmed-campaign/live-baseline/coverage-start.log)
· [Capture](../../evidence/P0-05-native-confirmed-campaign/live-baseline/capture.json)
· [Independent replay](../../evidence/P0-05-native-confirmed-campaign/live-baseline/independent-retained-baseline-verification.json)
· [Unbound product digest](../../evidence/P0-05-native-confirmed-campaign/live-baseline/baseline-unbound-product-digest.json)

The engine completed all 67 candidates at 23:17 MST. The terminal packet
binds the retained 29-method baseline, verifies the exact mutation archive
and retains every outcome. Assertion attribution, full-suite fallback and
whole-phase scoring remain open. [Terminal packet](P0-05-native-confirmed-terminal.md)
