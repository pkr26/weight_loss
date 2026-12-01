# P0-06 layout chooser contrast

The initial Release Light capture measured 2.90:1 on the layout chooser
button label. The chooser now uses adaptive primary text for both choices.
An independent reviewer confirmed the action and accessibility identity stayed
the same. The independent tester measured both labels at 13.75:1 in Light and
10.37:1 in Dark on iPhone 17e, iOS 27.2. Both labels rendered in full.
[Light capture](../../evidence/P0-06-layout-contrast/independent-release-light.png) · [Dark capture](../../evidence/P0-06-layout-contrast/independent-release-dark.png)

Both targeted Release XCUITests passed for chooser activation and cold-link
routing. This closes the measured chooser defect for P0-NAV-12. The broader
accessibility matrix remains open. The prior native mutation inventory is an
archived revision and the active campaign uses the reviewed corrected source.
[Independent test](../../evidence/P0-06-layout-contrast/independent-test.txt) · [Review](../../evidence/P0-06-layout-contrast/independent-review.json)
