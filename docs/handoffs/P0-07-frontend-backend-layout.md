# P0-07 production workspace layout

Production Apple code will use [frontend](../../frontend/README.md). APIs, SQL
migrations and service tests use [backend](../../backend/README.md). Both link
to the root contract package. The prototype and historical evidence remain
where they were.

All 118 affected package ownership paths moved to the new boundaries. Planning
validation now checks the workspace links and preserves SwiftPM target nesting
checks. The independent review and 59 planning-validator tests passed.
[Independent evidence](../../evidence/P0-07-frontend-backend-layout/independent-checks.json)

This closes the layout change. The first production project and backend
bootstrap are P1-01 and P1-04 after P0 advancement.
