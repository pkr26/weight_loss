# Identity confirmation survivor proposal

The new selected attempt stopped before baseline because the pinned
engine rejected host load of 150.81 on 15 cores. Engine and capture
exited 1, and owned-device cleanup exited 0. The attempt produced no
result report or mutation observation.
[Attempt log](aborted-attempt/campaign.log) · [Engine exit](aborted-attempt/exit.txt) ·
[Cleanup](aborted-attempt/cleanup-exit.txt)

The existing completed full-suite fallback already contains an
isolated, selector-free repeat of the exact built mutant. That
execution exited 0 and passed all 29 methods with zero failures. Its
deterministic mutant clone and source application bind to the exact
`false` to `true` change at line 48. The mutant product differs from
the bound passing stock product. The earlier selected-suite
observation passed 14 methods on the same canonical point.
[Survivor proposal](survivor-proposal.json) · [Sealed observation](sealed-observation.json) ·
[Passing stock binding](../../P0-05-native-full-suite-fallback/terminal/baseline-binding.json)

The proposal counts this candidate once as a conservative survivor
and gives it zero kill credit. The engine's raw verdict remains
`flaky`, and the primary remains 27/29. The existing raw records and
the aborted selected attempt remain visible. The repeat's raw
XCResult was removed by engine cleanup, and its command and result
remain in the sealed observation. The proposal establishes bounded
survival under the frozen suite. It supplies no equivalence claim
and admits no outcome to the whole-phase score.
[Original fallback row](raw-fallback-row.json) · [Original terminal packet](../../P0-05-native-full-suite-fallback/terminal/README.md) ·
[Artifact hashes](SHA256SUMS)

Independent code review and testing were both green on exact revision
`ddc6aed8df98960e4f055991e1a46d99663d3702`. The checks recomputed the
source splice and product bindings, replayed the full fallback
verifier, retained the aborted attempt and confirmed the full-suite
passing repeat. The proposal remains separate from whole-phase
admission.
[Review](independent-review.json) · [Test](independent-test.json)
