# PostgreSQL owner output observations

`verify.py --image PATH` uses the exact local PostgreSQL OCI archive and
the committed cache receipts. It performs an offline replay, verifies the
retained trust bindings, and writes the full JSON observation to stdout.
The archive SHA-256 is
`0500b43fad8e9ea118e3f4ea00f3ead8f6c43bea97c62ddf8fe706139f2f1484`.

The output includes the original row fields, historical and current
declaration states, exact matching recipe SHA-256 values, registered
recipe availability, and links to the separately verified candidate
notice records. The notice join replays archive members and compares its
complete serialized result against the independently reviewed index. The
NSS notice also binds to the separately signed source coordinates.
[Verifier](verify.py) · [Full observation](verification.json) ·
[Task acceptance](../../docs/tasks/P0-05-postgres-refreshed-owner-index.md)
