# P0-05 native End control cardinality

Separate code review and simulator testing passed on exact revision
`090213fca9cc89b043502538a8eac80179702066`. The Debug build retained the
same 29 declared and compiled methods. Both focused stock methods passed
on iPhone 17e, iOS 27.2 build `24B8117`, with Xcode 27.2 build `27B52`.
[Independent review](../../evidence/P0-05-native-end-control-cardinality/independent-review.json)
· [Independent test](../../evidence/P0-05-native-end-control-cardinality/independent-test.json)
· [Implementation build](../../evidence/P0-05-native-end-control-cardinality/implementation-build.json)

The isolated `mut_34521df3270cea7e` failed only the standard-text End
button assertion with two matches. The isolated `mut_24bf24b52603fa95`
failed only the post-tap End outcome assertion with two matches. Each
run matched the installation to the build before and after the test.
All three owned simulators were removed. The stock and exact mutant
test exports are retained with the original source point and build hashes.
[Stock](../../evidence/P0-05-native-end-control-cardinality/stock/verified-outcome.json)
· [Duplicate button](../../evidence/P0-05-native-end-control-cardinality/mut_34521df3270cea7e/verified-outcome.json)
· [Duplicate outcome](../../evidence/P0-05-native-end-control-cardinality/mut_24bf24b52603fa95/verified-outcome.json)

The earlier 67-point run remains an archived observation. A fresh
campaign on the revised test input still needs complete confirmation,
qualified assertion evidence and a full run for the uncovered candidate.
The focused checks admit zero outcomes to P0 phase scoring.
[Earlier sealed run](../../evidence/P0-05-native-current-preflight/terminal/README.md)
