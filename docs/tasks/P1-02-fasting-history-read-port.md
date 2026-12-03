# P1-02 fasting history read port

## Identity

P1-02-fasting-history-read-port is an IOS component owned by `/root` from
`82303db`. Separate independent code review and testing apply to the same
revision. It implements a portion of the P1 repository interface and supplies
a foundation for history consumers. Product requirement verification stays
with the owning feature packages.

## Outcome and scope

Define the raw read portion of `FastingRepository` in architecture §5.2.
Query by a workspace and stable session ID or a raw UTC interval. Reuse
`FastingSessionHistory` for the immutable return value and preserve the
already validated workspace and session order. Use the canonical half-open
session bounds from architecture §6.1 and treat active intervals as open-ended.
Store failures throw, while a successful missing lookup returns `nil`.

Own the new port, `FastingSessionHistory.swift`, its existing XCTest file,
this task, its handoff and evidence, and the shared status and backlog
bookkeeping. Keep calendar grouping, reporting-policy revision, observations,
adapters and storage or sync behavior with their owning work. There are no
schema changes or migrations.

## Acceptance and verification

The Swift 6 ProductCore package builds without platform dependencies.
Verify exact ID lookup and absence, adjacent interval endpoints, an empty
interval, active sessions and order/workspace preservation. Run the ProductCore
test suite with a separate review and test replay on the final revision.
D046 permits local P1 implementation. The parent package and phase retain their
existing prerequisites and acceptance gates.
[Repository contract](../architecture.md#52-required-ports)
