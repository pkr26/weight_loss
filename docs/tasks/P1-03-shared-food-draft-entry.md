# P1-03 shared Food draft entry

## Identity and scope

`P1-03-shared-food-draft-entry` is an IOS component owned by `/root` from
`3d6ebdd`. Separate code review and simulator testing must use the same
finished revision. It contributes to the navigation portions of Q-UX-02 and
Q-A11Y-01. D046 permits local P1 development while P0 acceptance is open.

Own `AppShellView.swift`, the new `SharedLoggingSheet.swift`, the generated
app project, `FastingAppLaunchTests.swift`, this brief, the handoff and
evidence directory, and the backlog and status map. Use the reviewed
Today/Explore/Me/conditional Meds organization. Global Add at each visible
root opens a logging chooser. Its Food choice and Today's Log food button
open one native draft editor. Dismissal keeps the original tab and stack
and requests accessibility focus on the originating action.

## Data and security

Use session memory for an unsaved note with explicit Keep and Discard
actions. Dismissal preserves a draft within the current session and
confirmed discard clears it. Hide draft text while the scene is inactive
under SEC-007. Simulator fixtures use synthetic text. Protected storage,
record creation, cloud services, and the complete meal lifecycle remain
with the owning packages. There is no schema or migration change.

## Acceptance and verification

Regenerate the Xcode project and run the focused hosted and UI regressions
on an owned simulator. Verify native navigation from Explore's Add through
Food, remaining tab and stack state, the same draft reopened from Today,
and explicit discard. Run existing navigation and large-text checks for
the affected shell. Physical VoiceOver and app-switcher capture checks
remain pending at P10-03. The P1-03 package retains its acceptance gates.
[Product navigation](../product-and-design.md#3-canonical-information-architecture)
· [Security](../security-and-privacy.md)
