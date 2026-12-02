# Native assertion provenance

Replay `python3 -B verify.py --repository /path/to/weight_loss` to generate
the full observation from the archived confirmed run and its frozen Git
tree. The report binds each source splice and build observation to the
archived primary XCTest case, failure text and frozen source frames. It
cross-checks the primary location across both XCTest exports and retains
their additional failure messages. It also binds the engine's sealed
repeat and pristine-control summaries to their distinct commands,
selectors and declared workspaces.

The provenance index supplies zero admitted outcomes. Deciding whether
each failure proves a product assertion and completing the full-suite
fallback remain separate steps. The full report is retained as gzip.
[Report](verification.json.gz) · [Verifier](verify.py) ·
[Task acceptance](../../docs/tasks/P0-05-native-assertion-provenance.md)
