# P0-06 global Add touch target

On Today, Explore, Me and explicitly enabled Meds, verify Add is a labelled,
hittable button. Sample the horizontal and vertical boundaries of a 44-point
target with window taps 22 points before and 21.75 points after the control's
center. The latter samples are one-quarter point inside the maximum edges,
which Core Graphics excludes from the rectangle. Each tap must open a fresh
Food chooser. Cancel it, wait for that chooser's dismissal and confirm Add is
hittable again on the original tab and root.
[Apple button guidance](https://developer.apple.com/design/human-interface-guidelines/buttons) · [Core Graphics rectangle membership](https://developer.apple.com/documentation/coregraphics/cgrectcontainspoint(_:_:)) · [Study protocol](../reviews/P0-06-prototype-protocol.md)

The first Release probe reported a 36-point accessibility frame on all four
roots. All 16 taps at 21-point offsets opened the chooser. A label sizing
experiment also reported a 36-point frame. The native button is retained. The
regression records its accessibility frame as the origin of the coordinate
measurements. `isHittable` remains a separate check for the accessible button.
[XCTest hit-point behavior](https://developer.apple.com/documentation/xcuiautomation/xcuielement/ishittable) · [XCTest window-coordinate tap](https://developer.apple.com/documentation/xcuiautomation/xcuicoordinate/tap())

Run `NavigationStudyUITests/testGlobalAddRespondsAcrossIts44PointTarget` in
Release on a compact iPhone 13 mini and a larger iPhone 17e simulator. On each
simulator verify standard and largest system text sizes, and cover both Light
and Dark in the matrix. Capture the `simctl ui` setting values, the effective
app layout identifier and all four route geometry attachments. Preserve the
XCResult test summary and direct tap evidence for the reviewed revision. The
previous contrast captures apply to the unchanged Add implementation.
[Native test suite](../../Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift) · [Contrast handoff](../handoffs/P0-06-route-contrast.md)

Execute the physical target checks during P10-03 and record the device,
settings, visible outcomes and independent review. [Physical verification ledger](../deferred-device-verification.md)
