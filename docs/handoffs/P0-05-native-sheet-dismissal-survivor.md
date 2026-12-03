# P0-05 native sheet dismissal repeat

The archived `mut_fb984bd31867ca39` changes `if !$0` to `if $0` in the
sheet visibility setter before `keepDraftAndClose()`. The current prototype
tree matches the fallback's frozen tree. The exact source splice, original
and mutated hashes, build digest and sealed command bind the candidate to the
full-suite repeat. [Reconciliation](../../evidence/P0-05-native-sheet-dismissal-survivor/reconciliation.json)

| Observation | Result |
| --- | --- |
| Original selected suite | 16 of 16 passed |
| Fallback stock suite | 29 of 29 passed |
| Fallback mutant primary | 27 of 29 passed, with exit 65 |
| Fallback repeat of the built mutant | 29 of 29 passed, with exit 0 |

The primary and repeat used the same simulator and no test filters. The
recorded repeat supplies one conservative survivor proposal with zero kill
credit. The raw engine verdict remains flaky. The 336 recorded primary
result-file hashes remain in the fallback packet. The temporary raw repeat
bundle was removed during cleanup. This checkout replayed the sealed records
and did not perform a new simulator run.
[Fallback custody](../../evidence/P0-05-native-full-suite-fallback/terminal/custody.json)
· [Initial campaign](P0-05-native-confirmed-terminal.md)

No product, migration or runtime change was made. Whole-phase admission
remains open. The known-zero picker, reopened editor focus, review host and
identity-Cancel candidates still need focused retests on a suitable simulator.

Separate code review and testing were green on `a53bbad`. The tester replayed
both sealed inventories and rejected eight altered inputs or claims.
[Code review](../../evidence/P0-05-native-sheet-dismissal-survivor/independent-review.json)
· [Independent test](../../evidence/P0-05-native-sheet-dismissal-survivor/independent-test.json)
