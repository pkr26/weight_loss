# P0-05 detached mutation approval

LEAD owns the phase gate, synthetic gate tests, P0 approval configuration and
workflow documentation. SYSTEM independently reviews and QA independently tests
the same revision. Baseline is `43d46e1` with the reviewed mixed-v1 worktree.

The planning validator mutation inputs include `docs/status.json`. A mixed
report containing that fingerprint cannot be approved by writing its digest
into the same status document. Put the two approved artifact digests in a
separate workspace file and keep a stable reference in phase status. The
approval file is a final review artifact outside the mutation inventory.

Prove that a report fingerprinting the status file can pass after independent
approval without changing those bytes. Reject unapproved and replaced evidence,
and approval paths outside the workspace. Retain the existing scope, threshold,
required packages and fail-closed behavior. No product or database migration.
