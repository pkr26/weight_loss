# P0-06 largest text on the large iPhone simulator

The current Mac ran Xcode 27.2 build 27B52 and the iPhone 18 Pro Max simulator
on iOS 27.2 build 24B8117. The Release study runs used Light appearance,
normal contrast and the largest system accessibility text size. They address
P0-NAV-12 and contribute to Q-A11Y-01 and Q-A11Y-03.
[Toolchain](../../evidence/P0-06-large-display-routes/toolchain.txt)

The initial run passed Food draft cancellation. The other routes exposed an
empty scroll-view snapshot, a disappearing native menu and an altered Meds
fixture value. Subsequent runs reached the saved Meds draft with its exact
text. A screen recording showed that the keyboard dismissal gesture started
inside the field, opening the system text selection menu above Keep.
[Initial result](../../evidence/P0-06-large-display-routes/initial-summary.json)
· [Viewport rerun](../../evidence/P0-06-large-display-routes/viewport-summary.json)
· [Recording evidence](../../evidence/P0-06-large-display-routes/keyboard-run.json)

The XCTest changes only affect the study harness. Menu swipes use the visible
menu viewport and a stable window reference. Draft review actions scroll their
own alert section. The recovery action uses the unobstructed content viewport.
Meds fixtures assert exact text and swipe in the editor margin before tapping
Keep. Both affected Meds methods passed in separate local implementation runs
on `a81fd14`. Save verified keyboard and editor dismissal, retained text
and exact usable tab order. Cancel verified that the keyboard returned to the
existing draft and typing continued. Food and Data Status had passed in the
preceding run before the Meds keyboard gesture was refined.
[Save result](../../evidence/P0-06-large-display-routes/save-summary.json)
· [Cancel result](../../evidence/P0-06-large-display-routes/cancel-summary.json)
· [Save settings](../../evidence/P0-06-large-display-routes/save-run.json)
· [Cancel settings](../../evidence/P0-06-large-display-routes/cancel-run.json)

Separate code review and testing were green on tested source `a81fd14`. The
tester ran all four Release methods on a fresh owned simulator with the same
only-tested configuration. All four passed with zero failures or skips. The
simulator reported a migration warning during setup. The app and runner
launched, the configured settings matched before and after, and the tester
shut down and deleted that simulator.
[Code review](../../evidence/P0-06-large-display-routes/independent-review.json)
· [Independent test](../../evidence/P0-06-large-display-routes/independent-test.json)
· [Independent result](../../evidence/P0-06-large-display-routes/independent-summary.json)

This component changes the native test input fingerprint. Earlier mutation
runs retain their frozen scope. Current phase admission requires fresh
qualification on the corrected native test tree. Full Keyboard Access,
remaining simulator configurations and the six-adult moderated study remain
open. Physical cases stay at P10-03. There is no app or data migration change.
