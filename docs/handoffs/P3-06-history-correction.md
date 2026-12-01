# P3-06 fasting-history correction domain

The pure correction operation accepts an explicit expected session and proposed
active start or completed interval. It preserves the session identity, target
and end reason, rejects stale or invalid proposals and revalidates the history
for overlap. Independent
[review](../../evidence/P3-06-history-correction/independent-review.md) and
[testing](../../evidence/P3-06-history-correction/independent-test.md) passed.
The host and iOS simulator suites passed 78/78, including a 1,296-case interval
oracle, and the Watch simulator Release build passed.

This is a domain-only component. It does not persist changes, implement
backfill or delete/undo, resolve user-entered time zones, synchronize or provide
an app interface. Correction does not authorize or clear a separate sticky
clock warning. Those integrations and the full P3 phase remain open.
