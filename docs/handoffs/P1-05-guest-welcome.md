# P1-05 guest welcome

The native iPhone app now presents a truthful welcome and an explicit guest
route to the existing shell. Only a nonsensitive welcome acknowledgement is
stored in ordinary preferences. [Independent review](../../evidence/P1-05-guest-welcome/independent-review.md)
and [independent testing](../../evidence/P1-05-guest-welcome/independent-test.md)
passed for clean install, guest continuation, relaunch, appearance, large text,
localization extraction, preference inspection and Release test-hook exclusion.

This is a bounded welcome component: complete onboarding, actual local tracking,
profile/consent flows, clinical eligibility and physical VoiceOver remain open.
