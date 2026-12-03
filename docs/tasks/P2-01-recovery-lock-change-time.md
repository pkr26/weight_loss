# P2-01 recovery lock identity

`P2-01-recovery-lock-change-time` starts at `a2af7da` under D048. The lead
fixes the recovery staging lock check. Separate code review and testing use
its final revision. This component contributes to P2-01.

An instrumented synthetic host run reproduced a recovery root failure
before the locator marker was written. Both stat calls returned the same
device, inode, mode, size, link count and modification time. Only the inode
change time differed. The lock check must accept that same file while
retaining protection and backup checks, symlink and hard-link rejection,
exclusive flock and exact directory contents. Keep the full metadata check
for detecting changed source snapshot bytes.
[Related reopen evidence](../handoffs/P2-01-v3-reopen-record-validation.md)

Own `RecoveryAdmission.swift`, its tests, this task, the handoff, evidence
and coordinated status. Exercise a deterministic change-time discrepancy
and mismatched identity controls. Rerun the host recovery tests with
synthetic fixtures. No store format or data migration is needed.
