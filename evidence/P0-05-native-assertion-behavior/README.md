# Native assertion behavior

The [ledger](attributions.json) assesses the actual failed behavior for
each candidate in the [reviewed assertion provenance](../P0-05-native-assertion-provenance/README.md).
Fifty rows trace directly to specific prototype behavior. Four show
changes to test diagnostics. Five require a focused retest. Every row
retains its evidence limit and links to the complete primary record,
including all additional failures, through its canonical digest.

The [17 text attachments](attachments.json.gz) preserve the actual
primary accessibility hierarchies and two doubled-label geometry
measurements. The stock geometry comes from the bound 29-method
baseline. The other 16 attachments come from the named primary mutant
bundles. The prior engine record supplies the repeated method failure
and selected pristine control receipts.

Run this command from the repository root.

```sh
python3 -B evidence/P0-05-native-assertion-behavior/verify.py --repository .
```

The verifier replays the frozen source and XCTest provenance, checks
every assessment link and compares the captured End geometry. It pins
the exact ledger bytes so any change to a judgment requires a new
review. The ledger and replay retain zero admissions and an unset phase
score.
