# P0-06 native study contrast

The first normal Light Release capture measured End at `3.57:1` and
four bordered action labels at `2.90:1`. A subsequent witness measured
selected Today at roughly `3.1:1`. The native editor also rendered a
faint placeholder despite an explicit SwiftUI prompt style. Its Dark
capture measured `2.48:1`. The app uses a deeper red End fill, adaptive
primary tint for the bordered actions and native tabs, and one permanent
Draft text label. The edit field keeps its accessible name, identifier,
focus and text binding. Existing selected tab actions and the End role
are preserved. [Original Light evidence](../../evidence/P0-06-route-contrast/initial-light-measurements.json) · [Tab and draft failures](../../evidence/P0-06-route-contrast/previous-tab-and-prompt-failures.json)

Independent review and testing cover
`e73e0d567d54004f1e5fb2af2e128815d3a80474`. The Release test used owned
iPhone 17e simulators running iOS 27.2 build `24B8117` and standard text.
The matrix measures 19 targets in each configuration. It compares 18
text targets to `4.5:1` and the Add symbol to `3:1`, without rounding
before comparison. All 95 measurements passed, with lowest text contrast
`6.07:1` and lowest Add symbol contrast `15.48:1`. The tester checked sampled pixel locations against
the real glyph and local fill. The temporary Bold Text and Differentiate
Without Color settings were observed in UIKit and SwiftUI in the combined
configuration and restored in Settings. Missing data and a recorded zero
still have distinct written explanations.

The earlier sampler rejected the Add glass gradient and the narrow
Explore lettering. The final sampler checks actual repeated opaque
pixels and uses the lowest ratio across the relevant adjacent fill
samples. In the earlier preserved Light screenshot, six solid Explore
pixels measured `16.64:1`. The numerical acceptance threshold stayed
constant. [Glass sampling](../../evidence/P0-06-route-contrast/initial-glass-sampling.json) · [Small tab lettering](../../evidence/P0-06-route-contrast/small-tab-stroke-sampling.json)

An additional run used the existing native test target and passed five
targeted compact Dark Release tests for largest-text End,
Food and Meds editor identity, Meds removal cancellation, Food draft
review, and draft recovery across a warm link. The current simulator
contrast evidence covers the enumerated samples. Physical display and
assistive-input checks remain pending at P10-03.

The touched SwiftUI file is in the P0 mutation inventory. The earlier
native campaign has no score. Run and verify the entire current native
inventory before P0 closure. [Runbook](../tasks/P0-06-route-contrast.md)

[Paired verdicts](../../evidence/P0-06-route-contrast/independent-review.json) · [Independent testing](../../evidence/P0-06-route-contrast/independent-test.json) · [Native regression run](../../evidence/P0-06-route-contrast/native-regression-summary.json)
