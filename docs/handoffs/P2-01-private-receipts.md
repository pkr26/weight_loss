# P2-01 content-minimized guest receipts

The unintegrated guest repository V2 retains opaque IDs, revision/status and a
validation digest for replay, rather than historical record payloads or
occurrence times. A replay returns receipt facts; callers read the current
record separately. V1 files are not silently migrated or deleted.

Independent [security review](../../evidence/P2-01-private-receipts/independent-review.md)
and [tests](../../evidence/P2-01-private-receipts/independent-test.md) passed
for synthetic data, including schema/row inspection, V1 preservation, replay
and failure cases. The unkeyed digest remains sensitive and may allow guessing;
actual erasure, snapshot retention, V1 migration, physical backup/protection
and health-data use are not verified.
