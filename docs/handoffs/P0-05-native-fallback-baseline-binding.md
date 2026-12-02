# P0-05 terminal fallback baseline binding

The verifier opens engine artifacts after the wrapper and engine close.
It checks the exact eight-point plan, selector-free baseline commands,
first-progress receipt, 29-method roster and simulator identity. It
compares the XCResult replay with the retained bytes and computes the
pristine code digest from the pinned engine implementation.
[Verifier](../../evidence/P0-05-native-fallback-baseline-binding/README.md) ·
[Capture and launch](P0-05-native-fallback-launch.md)

The cold replay used the earlier sealed stock XCResult and pristine
products with synthetic fallback receipts. It independently reproduced
29 passing methods and the earlier clean product digest. Initial
testing found four gaps in active-wrapper detection, command and build
timings, and conflicting progress markers. The final verifier rejected
all four. The actual fallback still needs its own bound terminal
receipt. [Cold smoke](../../evidence/P0-05-native-fallback-baseline-binding/cold-smoke.json)

Independent code review and testing were green on
`e7059356cd4d08271f2c0ef40f9c00b5ac90f85b`. Testing passed 17 positive
checks and 64 negative controls. The scope records zero admitted
mutation outcomes and an unset phase score.
[Final review](../../evidence/P0-05-native-fallback-baseline-binding/independent-review.json) ·
[Final test](../../evidence/P0-05-native-fallback-baseline-binding/independent-test.json) ·
[Initial review](../../evidence/P0-05-native-fallback-baseline-binding/initial-review.json) ·
[Initial test](../../evidence/P0-05-native-fallback-baseline-binding/initial-test.json)
