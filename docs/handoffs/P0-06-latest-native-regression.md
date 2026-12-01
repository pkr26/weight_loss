# P0-06 integrated native baseline

The independent tester ran all 19 XCUITests on iPhone 17e with iOS Simulator
27.2 and Xcode 27.2. All 19 passed in a single serial run. The frozen revision
includes cold and warm OS links, largest-text End, Debug Dark rendering and
conditional Meds. [Test record](../../evidence/P0-06-latest-native-regression/independent-test.txt)

| Protocol | Observed simulator evidence |
| --- | --- |
| P0-NAV-01 | Today and Add open the synthetic food draft. The Explore and Me paths reach their expected screens. |
| P0-NAV-02 | End appears with standard and largest text. Default and Debug Dark tests activate it. |
| P0-NAV-03 | Review, cancel, decline, future effective date and expired preview are exercised. |
| P0-NAV-04 | The saved Return dismissal remains after a tab change and process relaunch. |
| P0-NAV-05 | Preference cancel keeps the draft. Unknown eligibility cannot turn on the sample prompts. |
| P0-NAV-06 | The UI distinguishes missing data, zero, queued and acknowledged sample states. |
| P0-NAV-07 | Add preserves a draft across tab returns. Cancel restores keyboard typing and the expected private stack. |
| P0-NAV-08 | Cold links wait for layout choice. Warm links use draft review. Mutation parameters and record-ID paths are rejected. |
| P0-NAV-09 | Hidden Meds links reach Settings with the tab off. The local control enables the expected tab. |
| P0-NAV-10 | Save, Discard and Cancel preserve the appropriate session draft and restore the expected route. |
| P0-NAV-11 | Explore and Me display the same synthetic active attempt. |
| P0-NAV-12 | The largest-text End has an unclipped label in the Debug Dark capture. A separate Release check reproduced system Light and Dark at the chooser. Contrast and localization remain open. |
| P0-NAV-13 | Physical VoiceOver remains deferred to P10-03. |
| P0-NAV-14 | Reduce Motion and alternative input remain open. |
| P0-NAV-15 | Identity review, cancel, End and confirmation preserve or clear synthetic private state as specified. |
| P0-NAV-16 | Unavailable learning and unknown eligibility offer safe synthetic states, with manual End. |

This run covers one simulator configuration and the specified synthetic
fixtures. Broader protocol and moderated participant evidence remain open.
[Dark rendering capture](../../evidence/P0-06-dark-end/independent-dark.png) · [Release appearance check](../../evidence/P0-06-system-appearance/independent-test.txt) · [Study protocol](../reviews/P0-06-prototype-protocol.md)
