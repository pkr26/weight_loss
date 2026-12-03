# P0-05 implementation map browser refresh

## Identity and scope

LEAD owns `P0-05-browser-projection-refresh` on baseline `d01995c`. It
contributes to D033 and the P0-05 mixed phase inventory. Separate code review
and browser testing are due. The task has no product requirement IDs.

Regenerate the interactive map from the current backlog and status. Update
its P0 evidence summary and pin the installed, verified Chrome patch in the
existing browser plan. Retain the renderer source, viewer code, DOM tests and
20-point inventory. Own the map, browser pin, brief, handoff, evidence and
shared task ledgers. [Original browser admission](../handoffs/P0-05-browser-mutation-admission.md)

## Acceptance

The rendered map must be idempotent and the HTML outside the embedded data
must match the baseline. The projection must show P0 blocked and map the
current 63 work packages, 79 surfaces and 196 verification registry entries.
Use exact Chrome 158.0.8127.107. Require the clean 1,140 named checks, all 20
candidate observations, and an independently replayed component gate check.
Version drift, invalid syntax, missing anchors or missing observations cannot
count as kills. Render and check the Python map mutations on their exact
frozen input snapshot.

No product schema, workflow execution or user data changes are needed. The
browser result remains a component of the mixed phase gate. The latest
backlog and status may invalidate a renderer report when those inputs change.
