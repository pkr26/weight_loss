# P0-05 terminal native baseline binding

Independent code review and independent testing passed on exact
revision `5ed03ffa823c65686a3a4771556e51ec13cea387`. The cold
fixture combined real stock XCTest and product data with synthetic
terminal receipts. It bound all 29 passing methods, verified all
264 result files and 29 pristine product files, and reproduced
the pinned semantic product digest.
[Independent review](../../evidence/P0-05-native-baseline-binding/independent-review.json)
· [Independent test](../../evidence/P0-05-native-baseline-binding/independent-test.json)
· [Replay](../../evidence/P0-05-native-baseline-binding/README.md)

All 95 binder controls passed. The final binder checks the complete
Xcode commands, reported SDK and runtime, resolved policy, ordered
work unit, original sandbox, prepared simulator, full roster and
exact timestamps. The measured wall duration covers the closed
XCTest interval. Nine adaptive timeout examples matched the
compiled upstream Swift formula.
[Initial review](../../evidence/P0-05-native-baseline-binding/initial-review.json)
· [Initial test](../../evidence/P0-05-native-baseline-binding/initial-test.json)
· [Second review](../../evidence/P0-05-native-baseline-binding/second-review.json)
· [Second test](../../evidence/P0-05-native-baseline-binding/second-test.json)
· [Third review](../../evidence/P0-05-native-baseline-binding/third-review.json)
· [Third test](../../evidence/P0-05-native-baseline-binding/third-test.json)
· [Fourth review](../../evidence/P0-05-native-baseline-binding/fourth-review.json)
· [Fourth test](../../evidence/P0-05-native-baseline-binding/fourth-test.json)

The finished campaign bound its actual retained 29-method baseline and
pristine product digest. Mutant attribution, full-suite fallback and
phase scoring remain open. [Terminal counterpart](P0-05-native-confirmed-terminal.md)
