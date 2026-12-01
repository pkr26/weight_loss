# P0-06 simulator system accessibility settings

Exercise Bold Text, Differentiate Without Color and Reduce Motion on an
owned compact iPhone simulator. Use actual switches in the iOS Settings
app. Record the stock settings, each individual switch enabled, all three
enabled together and all switches restored. Require all three switches
already off at stock, with no taps to change them. For every case, verify that
End fits in the viewport, meets the 44-point target minimum, exposes its
label and reaches the expected synthetic notice.
[Display settings](https://support.apple.com/en-us/111773)
· [Interaction protocol](../reviews/P0-06-prototype-protocol.md)

Use a fresh archive of the reviewed revision. Append the
[supplemental XCTest](../../evidence/P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift)
to the archived native UI test source. Append the
[probe modifier](../../evidence/P0-06-system-accessibility-settings/AccessibilitySettingsProbe.swift)
to the archived app source and attach it to the Release branch's
`NavigationStudyView()`. The modifier writes effective UIKit and SwiftUI
flags to the synthetic app's cache on launch. The launch environment
value identifies each test case. iOS Settings controls the flag values.

Build the existing NavigationStudy scheme in Release and run only
`testSystemAccessibilitySettingsKeepEndAvailable` on the owned simulator.
Retain the actual system appearance, contrast and text size. Retain the
exited XCTest bundle, Settings switch observations and all six app-process
JSON snapshots. Check the snapshots after XCTest exits. Require exactly
one snapshot per case and the expected UIKit and SwiftUI flags in each.
Use separate independent review and testing on the same final revision.
The first replay verified the stock and individual flags and End actions.
The combined case's Accessibility tap remained on the Settings root.
Reveal the Settings root button between its overlays and verify the
destination and Back transitions before operating any switches.

This component checks the three system settings and the synthetic End route.
Sound, haptics, locale and other protocol cases retain their own evidence.
Physical-device cases remain pending at P10-03.
