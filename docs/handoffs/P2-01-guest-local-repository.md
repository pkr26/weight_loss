# P2-01 guest local repository

A release-capable but unintegrated local-only guest repository stores a bounded
record and command receipt in one SwiftData transaction. It validates workspace
revision/receipt consistency and distinguishes replay from conflicting command
reuse. It does not create a cloud outbox or account generation. Independent
[security review](../../evidence/P2-01-guest-local-repository/independent-review.md)
and [testing](../../evidence/P2-01-guest-local-repository/independent-test.md)
passed with synthetic data, including cross-process replay, failures and
semantic corruption.

It is not approved for real health data or wired into the app. Receipt payload
retention, snapshot/erasure lifecycle, device rotation/recovery and physical
protection/backup are still open. The existing V1 receipt holds old payloads,
so it must not be promoted to health-data use.
