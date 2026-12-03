# P1-03 shared Food draft entry

Global Add is available on the visible tab roots and opens a native logging
chooser. Its Food choice and Today's Log food action open the same draft
editor. A session-only note can be kept across dismissals and reopened from
either entry. Confirming Discard clears it. The shell keeps the active tab
and stack and requests focus on the initiating control when the sheet closes.
[Shell](../../frontend/Apps/iOS/FastingApp/AppShellView.swift)
· [Shared editor](../../frontend/Apps/iOS/FastingApp/SharedLoggingSheet.swift)

Implementation checks and separate code review and testing passed on
`1e3ee0970da4e02351550f9178ab32c103f2bb29`. A fresh independent iPhone 17e
simulator on iOS 27.2 build 24B8117 passed all three Debug UI cases with
zero failures, skips or runtime warnings. They cover the shared draft and
preserved Settings stack, Add at the largest text size, and the optional
Meds tab regression. Regeneration reproduced all 102 frontend files.
[Local checks](../../evidence/P1-03-shared-food-draft-entry/implementation-checks.json)
· [Code review](../../evidence/P1-03-shared-food-draft-entry/independent-review.json)
· [Independent test](../../evidence/P1-03-shared-food-draft-entry/independent-test.json)

The note stays in memory for the app session and the editor hides it when
the scene becomes inactive. Actual VoiceOver focus and app-switcher capture
remain due at P10-03. This work has no data migration. The P1-03 package
and P0/P1 acceptance stay open.
[Deferred checks](../deferred-device-verification.md)
