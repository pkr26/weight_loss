# P0-06 simulator silent presentation

Code review and simulator testing cover
`8a00c9dfb5f598ecfc142091e90570ed780cf80f`. The underlying navigation
tree is `527244ca9970d15d1054af408635c164962624bf`. Each test used a
fresh iPhone 17e simulator on iOS 27.2 build `24B8117`, the Release
scheme, locale `en_US` and time zone `America/Phoenix`.

| Configuration | Owned simulator volume before and after the route | App-process audio volume | UIKit and SwiftUI Reduce Motion | App haptic playback capability |
| --- | --- | --- | --- | --- |
| Stock | 60 and 60 | 0.6 | Off and off | Unavailable |
| Muted | 0 and 0 | 0 | On and on | Unavailable |

Both configurations passed the same assertions. The labelled End
control was visible and at least 44 points on each axis. Its result
said no fast exists or was changed. Food draft review explained the
synthetic storage boundary. Cancel preserved the draft and restored
text editing, while the explicit session save opened History. History
showed its unavailable record and chart details. Its visible End route
returned to Today and the Food draft was still available.

The muted test read back Reduce Motion off after the route and the
runner restored the original volume of 60 on the same UUID. Both owned
simulators were disposed of. The app observer sampled settings and hardware
capabilities without creating audio or haptic playback. Four controlled
wrong-device or volume results were rejected on the actual script paths.
The earlier reviewer found that standalone Bash volume guards could
continue under failure. Explicit aborts and the negative controls verify
the repair. [Runbook](../tasks/P0-06-silent-presentation.md)

This result covers visual access on the selected simulator with sound
muted and haptic playback unavailable. Signed-device Silent Mode,
vibration controls and motor output remain pending in P10-03. Assistive
keyboard traversal, Switch Control and Voice Control remain open in their
respective verification. [Physical verification ledger](../deferred-device-verification.md)

On the superseded `109f099` replay the guest consumed the first restore
tap and the value stayed on. On the final independent run the first
restore tap again left the switch on. The runner rechecked its value,
retried once and observed `1 → 0`. Both outcomes are retained.
[Paired verdicts](../../evidence/P0-06-silent-presentation/independent-review.json) ·
[Independent testing](../../evidence/P0-06-silent-presentation/independent-test.json) ·
[Superseded failure](../../evidence/P0-06-silent-presentation/superseded-muted-restoration-failure.json)
