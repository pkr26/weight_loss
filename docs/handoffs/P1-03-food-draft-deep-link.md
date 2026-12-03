# P1-03 Food draft deep link

The development URL `dev.local.fastingapp://open/food-draft` opens the same
Food draft used by Today and Add. A cold launch presents the regular guest
welcome first. Warm delivery preserves the selected tab and its navigation
stack. An Add chooser opens its existing Food destination. A delivery to an
already open editor keeps the draft and any discard confirmation in place.
[D047](../decisions.md#d047--december-3-2026-use-a-development-food-draft-link)
· [App link](../../frontend/Apps/iOS/FastingApp/AppLink.swift)

The parser accepts the exact route and rejects added path components, query
data and other URLs. The built app declares the single scheme with the Editor
role for this URL type. Deliveries have distinct identities so rapid repeated
links can be consumed without reopening a dismissed editor.
[Built plist](../../evidence/P1-03-food-draft-deep-link/built-link-plist.txt)
· [Apple URL type fields](https://developer.apple.com/library/archive/documentation/General/Reference/InfoPlistKeyReference/Articles/CoreFoundationKeys.html#//apple_ref/doc/uid/TP40009249-SW13)

Implementation checks on `04172c63c71de405b872827ed33b1cd713c1ce07` passed
four native UI tests on an owned iPhone 17e simulator with iOS 27.2 build
24B8117. These cover cold delivery through welcome, warm Settings and draft
preservation, repeated delivery during discard and route input rejection,
and the existing Today and Add flow. Independent code review and testing
approved the same revision. The independent tester repeated all four UI cases
on a separate simulator and rejected 34 altered URLs using a host probe.
Both owned simulators were removed after testing. The raw results are
retained locally in `raw`.
[Implementation checks](../../evidence/P1-03-food-draft-deep-link/implementation-checks.json)
· [Test results](../../evidence/P1-03-food-draft-deep-link/lead-tests.json)
· [Pilot findings](../../evidence/P1-03-food-draft-deep-link/pilot.json)
· [Code review](../../evidence/P1-03-food-draft-deep-link/independent-review.json)
· [Independent test](../../evidence/P1-03-food-draft-deep-link/independent-test.json)

The route opens a session-only draft. There is no data migration. Additional
routes, public URL association and physical VoiceOver verification remain in
their owning packages. P1 acceptance still follows D045.
[Deferred checks](../deferred-device-verification.md)
