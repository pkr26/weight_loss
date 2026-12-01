# P0-06 system accessibility settings

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `d955c4132fc602aa139a2cf07b4b451087dd4af2`.
The compact iPhone 13 mini simulator ran the study in Release on iOS 27.2
(24B8117), Light, Large text and normal contrast. The test verified the
three stock switches without changing them. It exercised Bold Text,
Differentiate Without Color and Reduce Motion individually, enabled all
three together, then restored them.
[Review](../../evidence/P0-06-system-accessibility-settings/independent-review.json)
· [Independent test](../../evidence/P0-06-system-accessibility-settings/independent-test.json)

Eighteen actual Settings observations and six app-process snapshots agreed
with the expected UIKit and SwiftUI flags. End stayed fully visible and
operable before scrolling and produced the same synthetic notice in all
six settings combinations. The smallest measured target was 145.33 × 58
points. The in-app probe ran only in the archived simulator build.
[XCTest result](../../evidence/P0-06-system-accessibility-settings/matrix-summary.json)
· [Combined snapshot](../../evidence/P0-06-system-accessibility-settings/snapshots/p0-accessibility-combined.json)

The first replay's navigation failure remains in the evidence. The
independent final console contained the Apple duplicate accessibility
loader class warning, and the XCTest report recorded zero runtime warnings
or failures. The remaining simulator protocol and moderated study are
pending. Physical-device testing stays at P10-03.
[Earlier result](../../evidence/P0-06-system-accessibility-settings/settings-root-before-fix.json)
