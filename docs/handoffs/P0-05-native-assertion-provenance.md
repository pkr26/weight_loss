# P0-05 native assertion provenance

The offline replay covers all 59 proposed assertion kills from the earlier
sealed 67-point run. It recomputes each planned point identity and frozen
source splice, validates the resulting source and build hashes, and binds
the primary XCTest failure to the recorded command and raw artifact.
Both XCTest exports agree on 139 failure messages and locations. The
report retains 59 primary failures, 215 primary and caller frames, and 80
additional failure messages. [Offline replay](../../evidence/P0-05-native-assertion-provenance/README.md)

Every primary site is an explicit assertion in the frozen XCTest file.
The sealed runtime summaries show each named failure repeated and its
selected baseline control passed. The controls account for 15 exact
selections and preserve the recorded memoized receipts. The repeat and
control records retain typed observations and their declared workspaces.
Behavioral attribution and whole-phase admission remain open.
[Sealed run](P0-05-native-confirmed-terminal.md)

Earlier red findings covered inconsistent source, command, frame, build,
selection and control metadata. The corrected replay verifies the
canonical point digest, exact selection and primary assertion line. The
full report assigns zero admissions and leaves the phase score unset.

Independent code review and testing were green on
`655b76c738168267f367598b8dd2d1596e4ed7ff`. Testing passed 19 replay and
reconstruction checks and 42 negative controls. It independently
reproduced all 67 point digests with the pinned Swift encoding.
[Final review](../../evidence/P0-05-native-assertion-provenance/independent-review.json) ·
[Final test](../../evidence/P0-05-native-assertion-provenance/independent-test.json) ·
[Initial review](../../evidence/P0-05-native-assertion-provenance/initial-review.json) ·
[Initial test](../../evidence/P0-05-native-assertion-provenance/initial-test.json) ·
[Intermediate review](../../evidence/P0-05-native-assertion-provenance/second-review.json) ·
[Intermediate test](../../evidence/P0-05-native-assertion-provenance/second-test.json)
