# P10-03 physical-device verification

D045 moves physical-device execution to P10-03. Every entry below is pending.
The originating package still owns its nonphysical acceptance, test setup and
simulator or integration evidence. QA and IOS run these physical checks during
P10. SECURITY reviews the privacy and protection cases. Full QA and security
case results stay pending until all of their applicable steps pass.

| Origin | Physical checks | Status |
| --- | --- | --- |
| P0-05, O008, O011 | Supported iPhone and Apple Watch matrix in the [platform coverage plan](reviews/P0-05-platform-coverage.md), including minimum and current OS, compact and large screens, unsupported and supported Apple Intelligence configurations, and paired Watch availability. | Pending |
| P0-06, P0-NAV-12, P0-NAV-13 and P0-NAV-14 | VoiceOver walkthrough on the navigation study. Exercise Today, global Add, the Meds toggle and removal, save/discard/cancel, focus after sheet and tab changes, safe End and readable data status. Verify the 44-point Add touch target on Today, Explore, Me and enabled Meds with standard and largest text on compact and large phones. Pair a physical keyboard, verify Full Keyboard Access focus with Tab and Shift-Tab, and use Space to select the layout and activate labelled End. Run the physical text-size, appearance and contrast variants. Exercise End, Food draft correction and History with Reduce Motion, physical Silent Mode, audio off and vibration off. Record actual audio and motor behavior and confirm the visible actions and outcomes. [Study protocol](reviews/P0-06-prototype-protocol.md) · [Add touch target](tasks/P0-06-global-add-target.md) | Pending |
| P0-06, P0-NAV-12 | On the shortest supported phone display, use the largest Dynamic Type and long localized labels. Confirm the full End label and target fit in the viewport, activate End, and reach the resulting notice. Verify the shortened study banner retains its complete accessible disclosure. [Compact layout checks](tasks/P0-05-native-layout-remediation.md) | Pending |
| P0-06, P0-NAV-13 | Verify actual assistive focus returns to Add after Cancel in the chooser, stays in the editor through draft-review Cancel, and returns to Today End after ending from the editor. Verify announcements and the retained draft. [Root focus requests](tasks/P0-05-native-root-focus.md) | Pending |
| P0-06, P0-NAV-14 and Q-A11Y-04 | Exercise the applicable Voice Control and Switch Control variants on a supported physical iPhone. Confirm the input settings, then use the selected assistive input to reach and activate the labelled End control and replay Food draft correction and History. Record spoken control names or scan order, selected controls, focus, visible outcomes and settings restoration. [Study protocol](reviews/P0-06-prototype-protocol.md) · [Apple accessibility testing guide](https://developer.apple.com/documentation/accessibility/performing-accessibility-testing-for-your-app) | Pending |
| P1-03, Q-A11Y-02 and ST-04 | In the product shell, open the Food draft from Today and Global Add on each available tab. Verify VoiceOver focus returns to the initiating action on dismissal, Add and Keep are reachable at the largest text size, and the app switcher hides synthetic draft text. | Pending |
| P1-05, Q-A11Y-02 | Open Account & privacy from Settings on a guest device. Verify VoiceOver announces the guest account state and each cloud purpose's availability distinctly, and that back navigation returns to Settings with valid focus. | Pending |
| P1–P2, P10-02 | App-switcher redaction, guest onboarding, locked/relocked storage, sidecars and scratch files, device-only Keychain, backup exclusion/extraction, offline migration/restart, identity switch, guest promotion, stale-device reset/deletion and local export cleanup. Run the hardware portions of ST-01–04, ST-12, ST-19 and the related lifecycle cases. | Pending |
| P3-05, P3-07 | Signed supported-phone start/end/edit, termination/relaunch/reboot, clock change and DST/travel, offline retries, low storage and protected-store recovery, deletion/undo and accessible early stopping. Verify physical multi-device conflict/reconnection and actual notification authorization, timing, quiet hours, rescheduling, cancellation, generic lock-screen copy and deep links. | Pending |
| P4-03–P4-07 | HealthKit permission changes, partial denial/revocation, locked state, source deletion/reimport, consent and provenance. Exercise physical partner watch/phone sync where applicable and approved medication tracking recovery and notification privacy. Includes the hardware portion of ST-14. | Pending |
| P5, P8 | Photo picker/camera and barcode capture, IO and permission cancellation, offline/manual recovery, on-device AI availability/fallback and audio/video playback with assistive technology. Exercise product capture/redaction on supported hardware. | Pending |
| P6–P7 | History/large-data rendering, chart and award accessibility, physical audio/haptics and system sharing with preview, cancel and privacy on supported devices. | Pending |
| P9-01–P9-05 | Signed phone and Watch widgets, Siri/App Intents, complications, supported controls, app-icon shortcuts and any selected Live Activity. Exercise paired, unpaired, locked, offline, reconnected and reinstalled states, stale/privacy redaction, consent withdrawal, duplicate/pending commands and current contextual eligibility. Verify Start/goal changes against current phone policy and safe End against active identity/generation/session. Includes the hardware portion of ST-04. | Pending |
| P10-02–P10-05 | Full signed archive and entitlement/privacy verification, permission combinations, minimum/current OS, assistive input, device performance/memory/energy, long history, migrations, sync and crash/recovery. Reconcile the device portions of security and release drills with the corresponding release evidence. | Pending |

The [quality registry](quality-and-testing.md) assigns level `D` to the
following full cases. P10-03 must reconcile the physical steps for every ID
against the original case criteria.

| Case group | Deferred hardware coverage |
| --- | --- |
| Onboarding and fasting | Q-ONB-01, Q-ONB-03, Q-ONB-04, Q-TIM-01, Q-TIM-02, Q-TIM-06, Q-TIM-08, Q-TIM-09, Q-TIM-10, Q-PLAN-03 |
| Food, health, insights and sharing | Q-FOOD-01, Q-FOOD-03, Q-FOOD-08, Q-HEALTH-01, Q-HEALTH-02, Q-HEALTH-03, Q-HEALTH-06, Q-AWARD-05, Q-CHAL-05, Q-CHAL-06 |
| AI, content, medication and reminders | Q-AI-01, Q-AI-02, Q-CONTENT-02, Q-MED-03, Q-MED-06, Q-NOT-01, Q-NOT-02, Q-NOT-03, Q-NOT-04 |
| Data, sync and Apple surfaces | Q-DATA-01, Q-DATA-02, Q-DATA-05, Q-DATA-06, Q-DATA-07, Q-DATA-08, Q-DATA-09, Q-SYNC-01, Q-SYNC-02, Q-SYNC-03, Q-SYNC-05, Q-SYNC-06, Q-APPLE-01, Q-APPLE-02, Q-APPLE-03, Q-APPLE-04, Q-APPLE-05, Q-APPLE-06, Q-APPLE-07, Q-APPLE-08 |

As each originating package closes its phase-due work, add any newly identified
hardware-only cases with their owning package, prerequisites, expected behavior
and pending evidence. At P10 record the actual hardware, OS, build, fixtures,
result, artifact and independent reviewer for each check. Keep any missing or
failed result open and withhold release readiness until every required check
passes.
