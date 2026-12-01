# P0-05 native campaign before the contrast corrections

The frozen build used `e1a16d309b566c7cddab6f20863dfe3d03369ffd`
and plan `plan_84852195274eb36f`. The original native suite completed
its 26-test baseline and per-test attribution attempts. This run stopped
after the measured contrast failures led to source edits in the native
mutation inventory. The first signal stopped new candidates. The second
terminated the remaining in-flight work. The process exited with code
7. The old seed and owned clone have been removed.
[Signal record](../../evidence/P0-05-native-precontrast-interrupted/supersession-request.txt) · [Simulator cleanup](../../evidence/P0-05-native-precontrast-interrupted/owned-simulator-cleanup.json)

The engine reported 15 completed observations for 66 planned points.
Eleven carry its assertion-kill label and four survived. Fifty-one have
no result. The verifier rechecked all 15 archived records and rejected
the incomplete run. There is no phase score. Keep these earlier results
as diagnostics for the new source, with exact re-execution required.
[Terminal report](../../evidence/P0-05-native-precontrast-interrupted/results.json) · [Plan](../../evidence/P0-05-native-precontrast-interrupted/plan.json) · [Evidence verification](../../evidence/P0-05-native-precontrast-interrupted/partial-verification.json)

| Surviving point | Mutation | Selected tests that passed |
| --- | --- | --- |
| `mut_0e2a98617af84ca9` | Reverses the condition tracking presentation changes. | 25 |
| `mut_3038ff33a9a96456` | Disables vertical fixed sizing of the End label. | 25 |
| `mut_31d74f5381a3bb54` | Swaps the compact accessibility title presentation branches. | 25 |
| `mut_4dc3be9d7bebfb6f` | Reverses the guard for restoring root accessibility focus. | 21 |

The corrected contrast source requires a fresh complete run after
addressing the repeatable test gaps. The detached P0 approval remains
empty. [Contrast evidence](P0-06-route-contrast.md)
