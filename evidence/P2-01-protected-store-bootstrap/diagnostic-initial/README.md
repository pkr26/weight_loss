# Initial independent P2 store test failures

The independently frozen candidate `ProtectedFixtureStore.swift` SHA-256
`2bc6ff4dc5fa6be704e47ca73b5a00eee7afbfe0c978e159b53aaf67715bf30b`
was tested on an independently created iPhone 17e simulator running iOS 27.2.
The full run executed 27 tests: 25 passed and two byte-preservation assertions
failed. A live-WAL incompatible-schema preservation case did pass. The full
result bundle and console log remain at
`/tmp/p2-independent-run.BbBYw0wm/Debug.xcresult` and
`/tmp/p2-independent-run.BbBYw0wm/ios-tests.log`; the result summary and failure
lines are retained alongside this note. All data and paths were synthetic.

A separate no-reopen/no-unlink control in `DiagnosticProtectedStoreTests.swift`
observed changes in SQLite, WAL and SHM between immediately before and after
releasing the store actor; WAL went from 61,832 bytes to zero. Later samples in
that single run remained stable for approximately four seconds. Fifteen
immediate reopens returned the expected synthetic record. These results are
consistent with checkpointing, but do not establish that all processes are
quiescent after actor deinitialization or prove a cross-process race absent.
The full diagnostic output is in `teardown-diagnostic.log` and its result bundle
is `/tmp/p2-independent-run.BbBYw0wm/TeardownDiagnostic.xcresult`.

The candidate is not green. The source and fixture lifecycle require further
review and a new independent test after correction. Real-device file protection,
locked-device behavior and backup/restore remain unverified.
