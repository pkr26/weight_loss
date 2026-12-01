# P0-06 End in Dark appearance and largest Dynamic Type

LEAD owns the accessibility fixture in `Prototypes/Navigation/NativeUITests/`
and the affected study banner, End label and test setup
from baseline `43d46e1` with the reviewed P0 worktree. SYSTEM reviews and QA runs
the same revision independently on a named iPhone simulator. The task
contributes to P0-NAV-12, Q-A11Y-01 and Q-UX-02.

Require the view to resolve Dark appearance, verify the largest configured text
style is effective and produces a taller End button than the smaller comparison,
and prove End is labeled, has a 44-point tap target and fits fully between the
navigation and tab bars without scrolling. Retain a native screenshot with an
untruncated label and button geometry at largest text before the tap. Assert the
synthetic End result. System-style setters did not update the study during the
tested simulator runs. The Debug study uses a launch-scoped appearance override
for this visual check. System-change behavior remains a separate gap.
