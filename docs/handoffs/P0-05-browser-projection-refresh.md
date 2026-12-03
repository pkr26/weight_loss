# P0-05 implementation map browser refresh

The generated map now reflects the latest P0 evidence and remains blocked.
It covers 11 phases, 63 packages, 79 surfaces and 196 QA and security registry
entries. Repeated generation leaves the same bytes. The HTML outside the
embedded data matches the previous revision.
[Projection receipt](../../evidence/P0-05-browser-projection-refresh/projection.json)

Chrome 158.0.8127.107 passed all 1,140 baseline DOM checks. All 20 browser
mutants failed named assertions. The renderer run recorded 21 of 21 kills and
no invalid, timeout or infrastructure outcomes. The mixed-gate regression
suite passed 39 cases. Each component reader accepted its report on the
reviewed input snapshot.
[Browser report](../../evidence/P0-05-browser-projection-refresh/browser-mutations.json)
· [Renderer report](../../evidence/P0-05-browser-projection-refresh/renderer-mutations.json)

The browser version is an exact pin for the local test runner. Renderer
mutation evidence depends on the specific status and backlog bytes. Later
bookkeeping can require a fresh renderer run. The mixed phase score and
approval remain open. There are no product or migration changes.

Separate code review and testing were green on `103f9c2`. The independent
browser run reproduced the report byte for byte. The independent renderer run
matched all 21 behavioral outcomes.
[Code review](../../evidence/P0-05-browser-projection-refresh/independent-review.json)
· [Independent test](../../evidence/P0-05-browser-projection-refresh/independent-test.json)
