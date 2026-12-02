# Full-suite native fallback terminal evidence

MutantKit 1.3.2 completed the eight-point fallback on frozen native
commit `20575840daedb99fd160d3f7749888261ead332a`. The run finished at
03:42 MST on December 2, 2026. The engine and owned simulator cleanup
both exited successfully and the cleanup receipt lists no remaining
owned devices. Every point built and ran against the full Debug suite.
The archived configuration, engine manifest and command receipts
record that coverage and selected tests were disabled.
[Console](campaign.log) · [Exact plan](plan.json) · [Resolved config](mutantkit.yml) ·
[Actual commands and evidence](sealed-observations.tar.gz) ·
[Engine manifest](engine-run-manifest.json) · [Cleanup receipt](launcher/cleanup-exit.txt)

All 19 terminal verifier checks passed. Tier B independently derived
all eight outcome classifications from the sealed observations. The
terminal baseline binding replayed all 29 stock test passes and
recomputed the same pristine product digest reported by the engine.
[Terminal verifier](terminal-verification.json) · [Baseline binding](baseline-binding.json) ·
[Candidate reconciliation](terminal-reconciliation.json)

| Candidate | Earlier outcome | Full-suite fallback outcome |
| --- | --- | --- |
| `mut_02753abeb94e1c22` | Flaky | Assertion kill reported |
| `mut_0e2a98617af84ca9` | Infrastructure failure | Flaky |
| `mut_3038ff33a9a96456` | Survived | Survived |
| `mut_5df9477a163f6899` | Survived | Survived |
| `mut_c5c930a571a8a25e` | No coverage | Survived |
| `mut_cabe4d320c1296e5` | Survived | Survived |
| `mut_e693b770de5dc684` | Survived | Flaky |
| `mut_fb984bd31867ca39` | Survived | Flaky |

The four survivors each passed all 29 tests with their mutation
active. The assertion export preserves the 14 primary failed methods
for the single proposed kill. Behavioral attribution remains pending.
This packet records zero admitted outcomes and leaves the phase score
unset.
[Raw engine report](results.json) · [Point-by-point comparison](terminal-observations.json) ·
[Assertion export](assertion-exports.tar.gz) · [Export index](assertion-index.json)

The eight primary XCResult bundles and retained stock XCTest result
and product files remain in the closed local run. The custody receipt
identifies their original locations. The inventory records the
relative paths, sizes and SHA-256 hashes of every primary XCResult
file. Raw sandbox confirmation records remain visible in the sealed
observations.
[Custody](custody.json) · [Primary XCTest file inventory](raw-xcresult-inventory.json.gz) ·
[Packet checksums](SHA256SUMS) · [Task acceptance](../../../docs/tasks/P0-05-native-full-suite-fallback.md)

Independent code review and testing were both green on exact revision
`eace12133088ad7862bc5534e7d51db36954895c`. The tester passed 21 checks,
including offline replay of all four terminal commands and validation
of all 2,346 raw primary XCTest files. The engine cleaned its
temporary confirmation and control XCResult bundles. The sealed
observations retain their recorded commands and results.
[Independent review](independent-review.json) · [Independent test](independent-test.json)
