# P1-05 guest privacy availability

Settings opens an Account & privacy screen that shows Guest status and
separate unavailable values for sync, cloud AI, cloud photo processing and
private sharing. Account access and consent for each purpose remain separate.
Photo processing also requires cloud AI permission. The screen gives the
current scope of this app shell and makes read-only status available to
assistive technologies.
[Native screen](../../frontend/Apps/iOS/FastingApp/GuestPrivacyView.swift)
· [Consent contract](../data-and-sync.md)

Implementation checks, independent code review and independent testing passed
on `d561181b7247762bc3a5e844199bc85d222659ef`. A fresh 17e on iOS 27.2
build 24B8117 passed both targeted Debug UI cases, covering guest status,
the four purpose states, return to Me Settings, and the Meds retry regression.
The independent simulator reported a setup migration warning and then launched
the app and completed both tests with zero runtime warnings. XcodeGen
reproduced 103 tracked frontend files byte for byte.
[Local checks](../../evidence/P1-05-guest-privacy-availability/implementation-checks.json)
· [Code review](../../evidence/P1-05-guest-privacy-availability/independent-review.json)
· [Independent test](../../evidence/P1-05-guest-privacy-availability/independent-test.json)

Individual consent choices, actual services, durable account behavior and
physical VoiceOver checks remain due in their owning work. There is no data
migration and neither P0 nor P1 acceptance is complete.
