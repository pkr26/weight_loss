# P0-06 system Dynamic Type checks

The lead owns this simulator-only component. The baseline is `8a95f68`.
Separate independent code review and testing must use the same final
revision. The existing release checks covered the largest End layout on
compact and large screens. This component uses the system content-size
preference on a dedicated compact simulator.

Use a fresh Git archive of the exact candidate revision. Append the
[supplemental test](../../evidence/P0-06-system-dynamic-type/SupplementalTypographyTests.swift)
to the archived `NavigationStudyUITests.swift` only. Build the existing
NavigationStudy scheme for testing in Release. Retain the 31-point End
target failure observed with the Extra Small system setting. Apply a
44-point minimum in the End label and verify the same expectation.
The earlier native campaign remains attached to its original source.
Run a fresh complete native campaign for the revised application source.

Set and query all 12 content-size values using `simctl ui`. Run
`testSystemTypographyKeepsEndVisibleAndOperable` for each with the light
appearance and normal contrast. Verify the End label, hit size and full
viewport and activate End without scrolling. Query the setting again after
each case. At standard and largest text, run the existing food draft
review, Explore and Me shared attempt, Meds preference and data status
navigation tests. Record exact XCTest methods, results, configuration and
any failures. Stop only the task simulator.

The compact standard-text run showed the keyboard covering the Meds
settings disclosure. The test gesture now dismisses the keyboard before
opening that control. Keep the existing draft resolution and focus
assertions and include their affected tests in the retest.

The largest-text receipt setup exhausted the old 16-gesture reveal bound
while traversing content more than 4,200 points high. Allow a larger bounded
traversal while retaining the on-screen and hittability checks and all route
assertions. Retain the original failures alongside the retest.
Once reset became reachable, the pinned End obscured the start of the
reverse scroll. Constrain both gesture endpoints to the visible content
between navigation, the pinned action, keyboard and tab bar.
Use the pinned action's observed frame even when XCTest marks it unhittable
during scroll transitions.
The oversized identity clear label also needs a tap within its visible
44-point region. Keep confirmation and receipt reset assertions after that
tap.
The largest-text Meds row can expose its label while the native toggle is
below the viewport. Scroll the native switch into the visible content before
toggling it, with the identified row as the accessibility fallback.
Before leaving reset setup, close the comeback section from a stable visible
position and verify the expanded receipt is gone. That keeps the subsequent
Data Status route independent of an earlier expanded section.
Data Status then reached the known-zero explanation. At the largest size the
native picker showed four pages and opened at 77% near the current selection,
so Pending was outside the rendered rows. Scroll the menu itself and verify
the selected state and explanation through the existing assertions.
The picker retest completed all Data Status assertions. The still-expanded
section prevented identity reset within the cleanup scroll bound. Close it
and verify that its picker disappears before running the usual receipt reset.
The rerun passed Data Status including cleanup. The largest Explore and
Food routes then failed to open their destinations after default XCTest
taps. The Food button's center was inside the pinned End frame. Check these
scroll controls against the unobstructed viewport before tapping and still
verify the Food draft and matched challenge identity through their routes.
Explore then passed. Food opened the editor and the correct draft review.
At the largest size, the native alert had a separate action scroll view below
its message. Scroll the actions to Cancel, check that the review closes, and
keep the existing draft retention and End assertions.

This scope contributes system text-size and key-route evidence. Additional
appearance, localization, assistive input and moderated study cases remain
separate. All physical-device cases are due at P10-03.
