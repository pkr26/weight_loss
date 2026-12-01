# P0-05 native root focus requests

Independent code review and independent testing are green on
`343a414a064c1d2e9fd5172df7b1e49ae7724927`. All three exact Debug
stock tests passed on an iPhone 17e simulator running iOS 27.2 build
`24B8117`. The requests followed Explore, release during the Add
chooser, return to Add, release during the editor and its draft review,
then return to Today End. The existing Warm link and Meds Cancel tests
also passed. Native typing resumed after Cancel and the same draft
remained available after End.
[Independent review](../../evidence/P0-05-native-root-focus/independent-review.json) · [Independent testing](../../evidence/P0-05-native-root-focus/independent-test.json)

The current pinned plan discovered 67 points. The independently applied
`mut_0e2a98617af84ca9` moved the chooser's root release to the closed
surface. `mut_4dc3be9d7bebfb6f` suppressed the Explore, Add and Today
requests and attempted root focus writes while the sheet was open. Each
failed the real focus regression with zero skips and matching build and
installed artifact hashes. Both direct outcomes are targeted diagnostics.
The complete campaign and phase score are pending.
[Presentation mutation](../../evidence/P0-05-native-root-focus/independent-presence-mutation-summary.json) · [Restoration guard mutation](../../evidence/P0-05-native-root-focus/independent-restoration-guard-mutation-summary.json)

The capped trace records actual app requests in an opted-in Debug simulator
build. The Release app binary and test bundle exclude the probe and its
test. The tester removed all owned simulators. Actual assistive focus and
announcements remain pending for P10-03.
[Release evidence](../../evidence/P0-05-native-root-focus/release-probe-absence.txt) · [Runbook](../tasks/P0-05-native-root-focus.md) · [Physical ledger](../deferred-device-verification.md)
