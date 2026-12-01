# P0-05 native preference review copy

Baseline `8cacb8b`. The lead owns the existing synthetic preference XCUITest
in `Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift`.
A separate reviewer and a separate tester assess the same frozen revision.

Under P0-NAV-05, the preference review describes the card that exists at the
time of the request. Verify that review before End tells users their active
sample card stays intact. After End, an existing draft still requires
review, but the copy describes the available navigation task. Retain the
test's assertions for unknown eligibility, cancellation and draft recovery.

Run the exact revised test on iPhone 17e Simulator, then apply the original
`mut_4f4ae24d137b3f28` branch swap in an isolated copy and check that both
states fail the intended assertions. Record the clean baseline, mutant
reproduction and paired verdicts. This is native test coverage for the
synthetic prototype. The full mutation campaign retains its separate gate.
