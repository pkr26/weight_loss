# P0-05 native layout remediation

Verify the largest-text Today title appears in the native Add toolbar row,
leaving space for the pinned End action. Record both bar frames as diagnostics.
The standard bar inherits its presentation from the native navigation context.
Check End remains fully within the content viewport and can be activated.
[Native tests](../../Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift) · [Apple title display modes](https://developer.apple.com/documentation/swiftui/navigationbaritem/titledisplaymode/inline)

Also combine the largest text size and doubled labels on the 375 × 667 point
iPhone SE (3rd generation) simulator. The stock investigation exposed a
clipped End label and the vertical-sizing variant showed a single ellipsized
line. Both exposed the complete semantic label. Examine the actual button
pixels, its frame and the visible viewport. The red fill must sit behind the
entire label, including the first and last lines. The shorter study banner
must leave room for the full End action and retain the complete accessibility
disclosure. Activate End and verify its one outcome is reachable. Use the
standard and larger simulator layouts to check the ordinary routes.
[Study UI](../../Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift) · [Apple adaptive layout](https://developer.apple.com/documentation/swiftui/viewthatfits)

Rediscover both historical layout mutations in the pinned native plan. Apply
each current plan point separately in scratch, verify the exact source bytes
and compare the same native tests to the clean build on the same simulator
configuration. Preserve the raw result bundles and visual evidence for stock
and each variant. A focused result is diagnostic until the complete current
campaign is independently verified. Preserve any surviving point and the
earlier interrupted inventory.
[Historical outcomes](../handoffs/P0-05-native-precontrast-interrupted.md) · [Full campaign runbook](P0-05-native-campaign.md)

The physical shortest-screen, largest-text and long-label cases are pending
at P10-03. [Physical verification ledger](../deferred-device-verification.md)
