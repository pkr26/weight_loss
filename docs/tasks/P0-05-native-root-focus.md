# P0-05 native root focus requests

Run `testRootFocusRequestsFollowTheSheetAndReviewLifecycle` in Debug on
the iPhone simulator. Select Explore, present the Add chooser and cancel.
The root must release focus while the chooser is open and request Add
after dismissal. The chooser's recorded model target is Add throughout
Cancel, so the return depends on the native dismissal callback.
[Root focus wiring](../../Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift) · [Native regression](../../Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift)

Open Food from Add, type a synthetic draft, open the allowed History link,
and cancel the pending review. Verify native typing resumes in the same
editor. End the task, confirm the Today focus request and reopen the
unchanged draft. Read the ordered focus requests after dismissal. The
trace must show releases while the sheet and review were open, followed
by Today End requests after the model closes the sheet.

The test opts into a bounded in-memory trace in the Debug simulator
build. It records the surface and focus target at the shared root binding
write. The existing layout caption carries its accessibility value only
during an opted-in launch. The trace includes synthetic control names
and modal state. It preserves the existing layout and excludes draft text.
Verify the Release build excludes this probe. The simulator evidence
establishes the app's focus requests. Track actual assistive focus and
announcements at P10-03.
[Apple focus binding](https://developer.apple.com/documentation/swiftui/accessibilityfocusstate) · [Physical verification ledger](../deferred-device-verification.md)

Verify the pinned current plan and reproduce the two historical
points independently. Compare the exact same Debug regression on
stock and each changed source. Retain the named assertion and ordered
trace from each result. The complete native campaign is a separate
phase requirement.
[Historical focus survivors](../handoffs/P0-05-native-precontrast-interrupted.md) · [Full campaign runbook](P0-05-native-campaign.md)
