# P0-05 focused known-zero mutation retest

The focused Debug run used two exact candidates from the 67-point inventory
and one Data Status XCTest on iPhone 17e, iOS Simulator 27.2 build 24B8117.
Independent launch review and testing were green on `079970c`. The stock
test passed, the pinned digest replay matched the pristine product, and all
19 engine archive checks passed.
[Launch review](../../evidence/P0-05-native-known-zero-retest/preflight-independent-review.json)
· [Launch test](../../evidence/P0-05-native-known-zero-retest/preflight-independent-test.json)
· [Pristine product binding](../../evidence/P0-05-native-known-zero-retest/stock-product-digest.json)

The engine reported two assertion kills. The raw primary bundles both show
the test selecting Explicit known zero and failing the explanation assertion
at line 726. Both then failed when the test tried to select Pending. The
engine repeats failed the same test methods and the pristine controls passed.
The engine removed its repeat bundles during cleanup. The sealed records bind
the repeat commands and failed methods, while the exact assertion locations
in the repeats remain unverified. Both candidates therefore stay unresolved
for phase admission. [Execution reconciliation](../../evidence/P0-05-native-known-zero-retest/execution.json)
· [Engine report](../../evidence/P0-05-native-known-zero-retest/engine-results.json)

The runner succeeded and the owned simulator was removed. The original
wrapper reported exit 1 because the automatic baseline capture expected a
canonical `/private/var` result path. During the same active run, a separate
capture used the system `/var` alias to reconcile the exact command and
retained the stock bundle and pristine build before teardown. The frozen
inputs and original failure remain recorded.
[Recovered capture](../../evidence/P0-05-native-known-zero-retest/stock-capture.json)
· [Recovery source](../../evidence/P0-05-native-known-zero-retest/capture-recovery.py)

The next evidence for these two points needs retained, unambiguous repeat
assertion details. The remaining native inventory and complete mixed P0 gate
remain open. There are no product data, schema or deployment changes.

Separate code review and testing were green on `29706c7` for the evidence
reconciliation. The tester independently reproduced the 19 archive checks,
the stock product digest and the two raw primary failures. Both candidates
remain unresolved under the same-site repeat criterion.
[Code review](../../evidence/P0-05-native-known-zero-retest/independent-review.json)
· [Independent test](../../evidence/P0-05-native-known-zero-retest/independent-test.json)
