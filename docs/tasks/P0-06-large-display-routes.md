# P0-06 largest text on the large iPhone simulator

LEAD owns `P0-06-large-display-routes` on baseline `b54b954`. It contributes
to P0-NAV-12, Q-A11Y-01 and Q-A11Y-03. Separate independent IOS review and QA
testing are required. The task applies to the synthetic navigation study.

Use the installed exact Xcode 27.2 build 27B52 with process-local
`DEVELOPER_DIR`. Export the exact navigation prototype tree to a fresh
directory. Create and own a fresh iPhone 18 Pro Max simulator on iOS 27.2
build 24B8117. Set the system to Light, normal contrast and the largest
accessibility text category. Query each setting before and after execution.

Run the four Release XCUITest methods for Food draft review cancellation,
Meds draft cancellation and removal, and Data Status interpretation. Check
the recorded app and UI test build, actual method roster, cancellation and
retention behavior, safe End, and the missing, zero, queue and acknowledgment
assertions. Preserve any failed method or incomplete environment attempt.
Shutdown or delete only the simulator created for this check.

The owned paths are this brief, matching handoff and evidence directory, and
the status and backlog ledgers. If product code or fixtures need a correction,
claim the exact affected files before editing and repeat all four methods
on the corrected revision. No application data or deployment changes are due.
Full Keyboard Access, remaining settings, and real moderated findings remain
separate. Physical checks stay at P10-03.
[Protocol](../reviews/P0-06-prototype-protocol.md)
· [Earlier compact matrix](../handoffs/P0-06-system-dynamic-type.md)

The initial Meds cancellation method exposed a zero-size scroll view as
Settings opened. XCTest rejected its activation point when the shared helper
queried hittability. The test file is now claimed for the helper correction.
Continue using the existing viewport, keyboard and draft assertions. Preserve
the initial failure and bind the next run to the corrected test source.

The Data Status method also lost its native picker collection view during a
drag. Calculate each gesture from the visible menu viewport with the window as
its reference. If the menu closes, reopen it once and retry the same option.
Retain all five state explanation assertions and the existing cleanup checks.

The Meds Save method observed an altered final word after editing and keyboard
dismissal. Use synthetic text ending in digits to avoid exercising system
word completion. Assert the exact input before dismissal and again after
reopening the saved draft. Use the same deliberate text fixture pattern for
the Cancel and keyboard-return check.

On the corrected build the Meds Cancel case reached the alert. The generic
gesture scrolled the message instead of the separately scrollable actions.
Reuse the existing Food alert action selection for both draft types and still
require the named action to be hittable before tapping.

The retest reached the Pending explanation and then missed the recovery
button in scrollable content. Apply the same unobstructed viewport check
used for the adjacent picker before tapping recovery. Keep the existing
recovery and acknowledgment assertions.

The saved Meds text matched on the retest. The tab count was queried before
the editor dismissal completed. Wait for the editor to disappear and the
restored Meds tab to become hittable before checking the same exact tab order.

The subsequent run passed three routes. The Save method still retained the
editor after tapping Keep with the keyboard open. Reuse the existing editor
scroll gesture to dismiss the keyboard and require Keep to be inside the
unobstructed viewport. Retain the editor disappearance and exact tab order
checks.

The screen recording revealed a native text-selection menu over Keep. The
swipe began inside the widened draft field. Use the sheet's visible side
margin for both drag endpoints so the outer editor scroll view receives the
gesture. Keep keyboard dismissal as a required assertion.
