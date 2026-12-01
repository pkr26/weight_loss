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

The independent stock run on the unchanged native tree is underway.
Actual capture, semantic product digest replay, kill confirmations,
uncovered-point fallback and whole-phase evidence remain pending.
