# Platform coverage plan

This satisfies preparation of a coverage plan, not execution of a device matrix.
P0-05 acceptance criterion 2 requires concrete testing-gap planning. O008 gates
device signing/integration and release; O011 names P9/P10 device verification.
Those later physical-device results are not prerequisites invented for P0. P0-06
still needs its actual native prototype, accessibility and participant evidence.

Current inventory evidence is a macOS 27 arm64 host with Swift 6.4 CLI. Full Xcode,
iPhone/watch SDKs, simulator runtimes and test framework/macro resources are not
available through the current developer directory. No iPhone/Watch/device-OS
inventory or signing evidence is asserted. Actual versions, hardware identifiers
minimized for evidence, build, locale, zone and permission state must be recorded
before each run; unknown is not a passed configuration.

| Coverage ID | Required configuration and owner | Execution and evidence gate |
| --- | --- | --- |
| PC-MIN | iPhone on iOS 18; IOS + QA | Acquire a compatible supported runtime or a dedicated signed test phone. Record exact OS/build. Run native compatibility, onboarding/manual fallback and accessibility cases in P1/P3–P5/P10. If the selected Xcode cannot run an iOS 18 simulator, retain that gap and obtain a real device; do not raise the deployment floor. |
| PC-COMPACT | Compact supported iPhone/screen, including largest accessibility text; DESIGN + QA | May share PC-MIN hardware if it actually meets the screen requirement. Execute all critical tasks without clipped End, lost draft or inaccessible action. First applicable native study is P0-06/P1; full-product coverage repeats in P10. |
| PC-INTERMEDIATE | One supported OS between minimum and current stable; IOS + QA | Pin an actually available compatible version before execution. Compile/deploy and run task/migration/availability suites at their owning phases; unavailable coverage stays open. |
| PC-CURRENT | Current stable supported iPhone OS and large screen; IOS + QA | Select and record the actual public stable release at execution, not a guessed version or beta. Pair with compact coverage. P0 prototype evidence never becomes a product/regression result. |
| PC-AI-UNSUPPORTED | Supported phone without compatible on-device AI; IOS + QA | Confirm capability from the actual adapter/OS. P5/P8 availability, manual fallback and no-silent-upload cases must pass; a mock is only unit evidence. |
| PC-AI-STATES | Eligible phone with AI enabled/disabled/model-not-ready/region-or-capability-unavailable; IOS + QA | Record each actual supported state. Test deadlines, consent and fallback in P5/P8; unavailable routes remain unverified instead of selecting cloud automatically. |
| PC-PHONE-DEVICE | Dedicated signed supported phone with controllable permissions, lock, offline and restart states; IOS + QA + SECURITY | P3-07/P3-05 and later framework flows require actual process/reboot/protected-data/reminder/Health/camera behavior. Use synthetic data and a test device; do not export personal Health data into CI. O008/O011 acquisition remains open. |
| PC-WATCH-MIN | Paired real Watch on watchOS 11 and compatible real iPhone; IOS + QA | Source/signing/availability prerequisites after P3/P5; full paired connectivity/locked/offline/reset/privacy results belong to P9/P10. Watch simulators cannot replace physical WatchConnectivity proof. |
| PC-WATCH-CURRENT | Current stable supported Watch OS, paired/unpaired/reinstalled/reachable/unreachable; IOS + QA | Record actual watch/phone OS/builds and pairing state. Can share hardware only when real tested configurations cover both requirements. P9/P10 repeat the full Apple suite. |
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

Current unblock sequence: obtain full compatible Xcode and native framework
resources; choose and record the prototype runtime; run P0-06/P1 native study;
provision PC-MIN/PC-PHONE-DEVICE before their owning device gates; acquire the
remaining AI and paired Watch coverage before P5/P8/P9/P10 claims. Purchases,
external recruitment and production distribution remain outside routine local
authorization. No gate or requirement is removed by this plan.
