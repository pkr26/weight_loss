# Sealed 67-point native run

MutantKit 1.3.2 ran plan `plan_627a45f4634d7d82` on the frozen
`09b9e5de37f0835110a9fb0eea0b192a9f727c43` prototype. The engine
finished at 12:49 MST on December 1, 2026. The launcher, verifier command,
and owned simulator cleanup exited successfully. The reconciler returned
1 for the incomplete assertion-confirmation check. Tier B matched all
67 observations. The verifier recorded 66 executed mutants, one uncovered
point, zero build failures, and zero infrastructure outcomes.
[Launcher receipts](launcher/exit.txt)
· [Console](campaign.log)
· [Plan](plan.json.gz)
· [Engine report](results.json.gz)
· [Sealed manifest and observations](sealed-observations.tar.gz)
· [Verifier](terminal-verification.json)
· [Reconciliation](terminal-reconciliation.json)
· [Raw file digests](raw-sha256.txt)

The engine categorized 61 points as killed by assertion, five as
survived and one as uncovered. The run used the default
`retestKilledMutants: false`; the archive has no assertion confirmation
records. The collector exported all 61 named failures from the retained
XCResult bundles. Two are errors caused by single-element queries matching
duplicate End controls or outcomes. Their intended product assertions
need explicit test checks. The retained survivor bundles each show only
one final selected XCTest, while their engine rows contain the larger
aggregate counts. All six non-kill observations remain in the inventory.
[Resolved YAML](mutantkit.yml)
· [Assertion exports](assertion-exports.tar.gz)
· [Independent route audit](independent-outcome-route-audit.json)

The engine baseline reports 29 passes and a clean build-product hash.
Its temporary sandbox was removed. The independently retained stock
XCResult contains all 29 named passes on the same frozen source tree,
with its own build and installed binary hashes. It supplies a separate
stock control. The campaign baseline bundle and binaries cannot be
replayed from the retained data.
[Independent baseline provenance](independent-baseline-provenance.json)
· [Independent stock result](../independent-full-stock.json)

| Engine classification | Exact mutation IDs |
| --- | --- |
| Survived | `mut_3038ff33a9a96456`, `mut_5df9477a163f6899`, `mut_cabe4d320c1296e5`, `mut_e693b770de5dc684`, `mut_fb984bd31867ca39` |
| Uncovered | `mut_c5c930a571a8a25e` |
| Recorded assertion labels needing direct cardinality assertions | `mut_24bf24b52603fa95`, `mut_34521df3270cea7e` |

The original terminal report and observations are kept in full. Raw
XCResult bundles remain in the local campaign cache referenced by the
receipts. This packet admits zero outcomes to the phase inventory and
supplies no P0 mutation score.
