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

This scope contributes system text-size and key-route evidence. Additional
appearance, localization, assistive input and moderated study cases remain
separate. All physical-device cases are due at P10-03.
