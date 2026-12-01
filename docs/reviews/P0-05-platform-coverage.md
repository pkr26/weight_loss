# Platform coverage plan

This satisfies preparation of a coverage plan, not execution of a device matrix.
P0-05 acceptance criterion 2 requires concrete testing-gap planning. O008 gates
device signing and release. O011 tracks the platform matrix. Under D045,
all physical configurations execute at [P10-03](../deferred-device-verification.md).
P0-06 still needs the remaining simulator and moderated participant evidence.

The original CLI-only observation predates the full Xcode 27.2 installation.
See the [native execution handoff](../handoffs/P0-06-native-execution.md) for the
current Simulator baseline. No iPhone/Watch/device-OS
inventory or signing evidence is asserted. Actual versions, hardware identifiers
minimized for evidence, build, locale, zone and permission state must be recorded
before each run; unknown is not a passed configuration.

| Coverage ID | Required configuration and owner | Execution and evidence gate |
| --- | --- | --- |
| PC-MIN | iPhone on iOS 18; IOS + QA | Acquire a compatible supported runtime or a dedicated signed test phone. Record exact OS/build. Run available simulator compatibility, onboarding/manual fallback and accessibility cases in P1/P3–P5. Run the physical cases in P10. If the selected Xcode cannot run an iOS 18 simulator, retain that gap and obtain a real device; do not raise the deployment floor. |
| PC-COMPACT | Compact supported iPhone/screen, including largest accessibility text; DESIGN + QA | May share PC-MIN hardware if it actually meets the screen requirement. Execute all critical tasks without clipped End, lost draft or inaccessible action. First applicable native study is P0-06/P1; full-product coverage repeats in P10. |
| PC-INTERMEDIATE | One supported OS between minimum and current stable; IOS + QA | Pin an actually available compatible version before execution. Compile/deploy and run task/migration/availability suites at their owning phases; unavailable coverage stays open. |
| PC-CURRENT | Current stable supported iPhone OS and large screen; IOS + QA | Select and record the actual public stable release at execution, not a guessed version or beta. Pair with compact coverage. P0 prototype evidence never becomes a product/regression result. |
| PC-AI-UNSUPPORTED | Supported phone without compatible on-device AI; IOS + QA | Confirm capability from the actual adapter/OS. P5/P8 availability, manual fallback and no-silent-upload cases require nonphysical integration evidence. Confirm actual hardware capability and behaviors at P10-03. |
| PC-AI-STATES | Eligible phone with AI enabled/disabled/model-not-ready/region-or-capability-unavailable; IOS + QA | Record each actual supported state. Test deadlines, consent and fallback in P5/P8 integration. Run the physical capability and state checks at P10-03. |
| PC-PHONE-DEVICE | Dedicated signed supported phone with controllable permissions, lock, offline and restart states; IOS + QA + SECURITY | P10-03 verifies the actual process/reboot/protected-data/reminder/Health/camera behavior originating in P3-07/P3-05 and later framework flows. Use synthetic data and a test device; do not export personal Health data into CI. O008/O011 acquisition remains open. |
| PC-WATCH-MIN | Paired real Watch on watchOS 11 and compatible real iPhone; IOS + QA | Source/signing/availability prerequisites after P3/P5; P9 exercises simulation and integration. Full physical paired connectivity/locked/offline/reset/privacy results belong to P10-03. Watch simulators cannot replace physical WatchConnectivity proof. |
| PC-WATCH-CURRENT | Current stable supported Watch OS, paired/unpaired/reinstalled/reachable/unreachable; IOS + QA | Record actual watch/phone OS/builds and pairing state. Can share hardware only when real tested configurations cover both requirements. Run the physical Apple suite at P10-03. |
| PC-ACCESS-LOCALE | VoiceOver, all Dynamic Type categories, dark/light/contrast/reduced motion, keyboard/Switch/Voice Control; English plus pseudo-localization/decimal-comma fixtures; DESIGN + QA | Begin on actual native P0/P1 study scope, repeat per feature/P10. Record exact input/device configuration and outcomes. Host CLI/model checks prove none of these UI states. |

The machine-readable matrix and exact QA links are in
`evidence/P0-05-platform-coverage/coverage-plan.json`. All rows are `planned_not_run`;
actual device/OS/build and execution evidence remain absent. IOS owns environment
provisioning, QA owns scenario execution/evidence, DESIGN owns interaction/access
findings, SECURITY owns privacy/permission interpretation, and LEAD obtains the
external signing/device resources. An actual named operator must accept each run;
these role assignments are not fabricated appointments.

Use America/Phoenix, New York DST transitions, date-line zones, decimal-comma
fixtures and local/remote-denied/offline states from the canonical quality plan.
No plan states a new physiological rule, health claim or language/territory launch.

For each run preserve case/version, synthetic fixture version, source/build,
hardware/OS/runtime, locale/zone, setup/actions, expected/actual result, artifact,
reviewer and limitations. Compiler availability guards need compile and actual
runtime evidence; an updated SDK alone proves neither baseline execution nor
unsupported-capability behavior. Separate simulator, device, AI and qualified
review evidence. A missing configuration cannot be averaged away by other passes.

Use the current toolchain and applicable simulators in each owning phase.
Provision the remaining hardware for P10-03, then run the original matrix and
record each result before release readiness. Purchases, external recruitment and
production distribution require authorization.
