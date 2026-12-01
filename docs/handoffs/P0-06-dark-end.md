# P0-06 Dark appearance at largest text

The first independent capture showed a visibly Light study view and a clipped
End label even though the XCTest assertions passed. The study now uses the
shorter “End sample fast” label, and the test checks the view's effective Dark
and largest Dynamic Type traits before retaining the screenshot.
[Original capture](../../evidence/P0-06-dark-end/independent-baseline-rendered-light.png)

All three final simulator checks and separate code review passed. On iPhone 17e
running iOS Simulator 27.2, End fit inside the unscrolled viewport with a
316.7 × 139.3 point frame. Its full label was visible, and tapping it activated
the synthetic task. A Release simulator build also passed.
[Final native screenshot](../../evidence/P0-06-dark-end/independent-dark.png) · [Independent test](../../evidence/P0-06-dark-end/independent-test.txt) · [Review](../../evidence/P0-06-dark-end/independent-review.json)

The fixture uses a launch-scoped Dark override in the synthetic Debug app.
System appearance setters left the view Light during the earlier runs, so this
captures real Dark rendering while system-change delivery remains pending. The
run supplies scoped P0-NAV-12 evidence. Contrast, localized text, other devices
and the deferred physical VoiceOver walkthrough remain separate checks.
