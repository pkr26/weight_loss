# P3-02 fasting session history validation

Implement a Foundation-only, value-semantic collection validator around the
reviewed FastingSession domain values. For one explicitly supplied workspace,
reject duplicate record IDs, foreign workspaces, more than one active session,
and overlapping nondeleted intervals. Treat intervals as [start,end), so an end
at the next start is allowed; an active interval is open-ended. Provide safe
add/replace operations that do not change the prior value when rejected and do
not silently end, delete, merge or move sessions. Preserve identity and absolute
instants.

This is synthetic pure domain logic, not a database constraint, concurrency
lock, sync conflict solution, clinical eligibility decision or app feature.
Test adjacency, nested/equal/overlapping intervals, active session placement,
duplicate/foreign IDs, replacement errors, ordering and unmodified state on
rejection. Independent review then separate tests are required. P2/P3 gates
and physical-device validation remain open.
