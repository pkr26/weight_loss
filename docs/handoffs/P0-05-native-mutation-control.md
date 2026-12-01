# P0-05 native SwiftUI mutation control

The same largest-text End test ran against baseline and isolated mutant on
iPhone 17e, iOS Simulator 27.2. The baseline passed. The changed build swapped
`==` for `!=` in the Today accessibility inset, compiled and launched. The
test failed when End disappeared from the second launch. The accessibility
hierarchy still showed Today and the largest Dynamic Type marker.
[Independent review](../../evidence/P0-05-native-mutation-control/independent-review.json) · [Independent test](../../evidence/P0-05-native-mutation-control/independent-test.txt)

The qualifying result is the failed existence assertion. A later lookup
failure followed from the absent element. The workspace app was left on the
unmodified revision. This proves one native test detects a known fault. The
full native mutation inventory and P0 approval remain open.
