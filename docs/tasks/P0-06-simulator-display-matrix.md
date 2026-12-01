# P0-06 compact and large simulator display checks

Baseline `1081cc5`. The lead owns the current simulator display check for
P0-NAV-12. Keep the native proof on the same frozen test and app revision as
the independent reviewer and tester. Use existing SwiftUI and XCUITest
entrypoints so this does not change the running mutation campaign's inputs.

Run the largest-text End regression on an owned compact iPhone and an owned
large iPhone simulator on the installed iOS 27.2 runtime. Use the Release
configuration. Set Light and Dark using the simulator system appearance.
Check that the large-text control stays wholly between the navigation and
tab bars, is at least 44 points per axis, exposes its full accessible label
and activates the synthetic End task.

Retain actual simulator model IDs, OS/build, appearance, result bundles and
failures. These checks add two display configurations. Physical execution
stays at P10-03. Localization, alternate input, full protocol variants and
moderated tasks retain their separate evidence.
