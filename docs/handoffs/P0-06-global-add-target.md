# P0-06 global Add touch target

Independent code review and independent testing are green on
`ecf52e53810924f4a3930b281419500032527e2e`. Release on iPhone 13 mini
and iPhone 17e simulators used iOS 27.2 build `24B8117`, standard and
largest system text, and Light and Dark. All 64 touches opened a fresh
Food chooser across Today, Explore, Me and enabled Meds. Every Cancel
dismissed the chooser and returned to the original tab and root. The
separate draft-return regression passed. All five tests passed, with
zero failures or skips. The tester matched the installed Release artifacts
in every run and removed both owned simulators.
[Independent review](../../evidence/P0-06-global-add-target/independent-review.json) · [Independent testing](../../evidence/P0-06-global-add-target/independent-test.json) · [Cleanup](../../evidence/P0-06-global-add-target/independent-cleanup.log)

Add reports a 36-point accessibility frame in these configurations.
The actual window touches sampled the directional limits of a 44-point
target at −22 and +21.75 points. Earlier runs at exactly +22 missed on
both axes. The final samples respect the excluded maximum edges and
require a fresh chooser and verified dismissal for every touch.
[Runbook](../tasks/P0-06-global-add-target.md) · [Earlier measurements](../../evidence/P0-06-global-add-target/initial-probes.json) · [Exact-edge failures](../../evidence/P0-06-global-add-target/previous-independent-test.json)

The native Add presentation and action are identical to the reviewed
contrast revision. The independently tested regression is now part of
the native suite. The full current mutation campaign, the moderated
study and physical checks are pending.
[Contrast handoff](P0-06-route-contrast.md) · [Physical verification ledger](../deferred-device-verification.md)
