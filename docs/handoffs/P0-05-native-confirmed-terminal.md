# P0-05 confirmed native terminal evidence

The engine completed plan `plan_baa75f5fa5ec80a6` at 23:17 MST on December
1, 2026. The frozen Git revision is
`20575840daedb99fd160d3f7749888261ead332a`. All 19 verifier checks passed
with Tier A complete. Tier B matched all 67 freshly observed results and
confirmed assertion retesting was enabled. The engine baseline binds all 29 named passes to
the retained stock product digest. Launcher exit and owned simulator
cleanup both returned `0`.
[Finished run packet](../../evidence/P0-05-native-confirmed-campaign/terminal/README.md) ·
[Baseline binding](../../evidence/P0-05-native-confirmed-campaign/terminal/baseline-binding.json)

| Raw outcome | Count | Exact non-kill IDs |
| --- | ---: | --- |
| Assertion kill | 59 | All exported for individual attribution |
| Survived | 5 | `mut_3038ff33a9a96456`, `mut_5df9477a163f6899`, `mut_cabe4d320c1296e5`, `mut_e693b770de5dc684`, `mut_fb984bd31867ca39` |
| Flaky | 1 | `mut_02753abeb94e1c22` |
| Infrastructure failure | 1 | `mut_0e2a98617af84ca9` |
| Uncovered | 1 | `mut_c5c930a571a8a25e` |

The flaky row reported different failing tests across mutant runs. The
infrastructure row lacks a passing clean control for the implicated tests.
Per-test coverage reported no execution for the uncovered line. The five
survivor rows used selected suites. Run every unproven point against the
full frozen suite, preserve its earlier outcomes, and inspect named
assertions before pooling results. No phase score is assigned.
[Raw engine report](../../evidence/P0-05-native-confirmed-campaign/terminal/results.json.gz) ·
[Non-kill provenance audit](../../evidence/P0-05-native-confirmed-campaign/terminal/nonkill-provenance.json.gz) ·
[Native fallback runbook](../tasks/P0-05-native-campaign.md)

Independent code review and testing were green on
`8d7a6455a9e58f7387b970df719037ee1072a408`. The tester passed all 26
checks. All 178 archived assertion exports match the retained originals.
Fresh XCTest detail export regenerated seven attachment UUIDs. The test
receipt preserves the original and replay hashes and verifies every other
field. [Final review](../../evidence/P0-05-native-confirmed-campaign/terminal/independent-review.json) ·
[Final test](../../evidence/P0-05-native-confirmed-campaign/terminal/independent-test.json) ·
[Initial review](../../evidence/P0-05-native-confirmed-campaign/terminal/initial-review.json) ·
[Initial test](../../evidence/P0-05-native-confirmed-campaign/terminal/initial-test.json)
