# P0-05 native product digest replay

Independent code review and independent testing passed on
`1fdee17ce05e673f37eedeade74c0188100d314e`. The verifier compiled
the exact pinned upstream MutantKit source with Xcode 27.2 build
`27B52`, using the default toolchain and macOS SDK.
[Independent review](../../evidence/P0-05-native-product-digest/independent-review.json)
· [Independent testing](../../evidence/P0-05-native-product-digest/independent-test.json)

The independent Mach-O implementation reproduced the combined
digest across four code-bearing files in the stock fixture. The
replay verified all 29 retained file hashes and passed all 23
controls, including changes to code and the recorded workspace.
The earlier malformed capture inputs now return a separate error
from a computed digest mismatch.
[Replay](../../evidence/P0-05-native-product-digest/README.md)
· [Initial review](../../evidence/P0-05-native-product-digest/initial-review.json)
· [Initial test](../../evidence/P0-05-native-product-digest/initial-test.json)

The stock fixture verifies the replay implementation. The fresh
campaign's actual baseline, confirmations and phase mutation score
remain pending.
