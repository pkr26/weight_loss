# P3-02 session history validation

The pure per-workspace history validator rejects duplicate IDs, foreign
workspaces, multiple active sessions and overlapping half-open intervals.
Adjacent sessions are permitted; rejected changes leave the original value
unchanged. Independent [review](../../evidence/P3-02-session-history-validation/independent-review.md)
and [tests](../../evidence/P3-02-session-history-validation/independent-test.md)
passed, including 1,225 independently calculated interval pairs. This is not
persistence, concurrency locking, sync arbitration or correction authorization.
