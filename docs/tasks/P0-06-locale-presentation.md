# P0-06 simulator locale presentation

Replay the same End, Food draft and History actions on compact iPhone
in four process configurations. Confirm the full End target fits
between the navigation and tab bars, has a label and measures at least
44 points on both axes. Confirm the Food text `1,5` returns
unchanged and History continues to describe unavailable data. Verify
the Today/Explore/Me tab centers mirror in the RTL configuration.
Retain the rendered screenshots, frames, accessibility labels and
actual app-process settings. [Study protocol](../reviews/P0-06-prototype-protocol.md)

| Configuration | Inputs | Required observations |
| --- | --- | --- |
| Stock | English, US region, America/Phoenix | US measurements, decimal point, Sunday, 12-hour display. |
| Metric | English, France region, America/New_York | Metric measurements, decimal comma, Monday, 24-hour display. The app keeps the declared sample window and its explicit Phoenix zone. |
| Expanded | US settings with Xcode double-length pseudolanguage | The native End label contains both copies of the string and its full target remains reachable. |
| RTL | Xcode 27.2 RTL pseudolanguage arguments | UIKit and SwiftUI both report RTL and the app's tab geometry mirrors. |

The formatter probe compares one fixed epoch and one explicit display
zone across both regional preferences. The prototype's StudyDay enum
already displays fixed synthetic sample days with an explicit zone.
It supplies a free-text draft field and fixed examples. Durable
measurement values, real clock-time input, and a week grid belong to
their later implementation and verification. [Apple locale testing](https://developer.apple.com/documentation/xcode/testing-localizations-when-running-your-app) · [Foundation hour cycle](https://developer.apple.com/documentation/foundation/locale/hourcycle-swift.property)

The exploratory compact Release runs confirmed that the single
`-AppleTextDirection YES` argument left UIKit and SwiftUI LTR on this
host. The pinned Xcode RTL scheme maps to both that argument and
`-NSForceRightToLeftWritingDirection YES`. The two-argument run exposed
RTL in both frameworks and moved the real native tab centers. A
SwiftUI-only direction override was also explored. The replay uses the
pinned Xcode scheme arguments. [Apple pseudolanguage guidance](https://developer.apple.com/documentation/xcode/preparing-your-interface-for-localization)

Run the [replay script](../../evidence/P0-06-locale-presentation/replay.sh)
from the repository root with an existing private output directory and
the exact Git revision. It builds the committed native study in a fresh
archive, appends the UI test and a read-only app observer in scratch,
starts one owned simulator, relaunches the app between cases, and
retains the result bundle, screenshots and effective settings. The
runner disposes of its simulator after collecting evidence.
