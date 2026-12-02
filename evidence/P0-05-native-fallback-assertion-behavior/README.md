# Native fallback identity review assertion

The fallback's single proposed kill, `mut_02753abeb94e1c22`, changes
`StudySession.requestIdentityClear()` to assign `false` to
`identityClearReview`. The `study.clearIdentity` button invokes that
method. The confirmation dialog uses the same property as its
presentation binding and supplies the `study.identity.confirm` action.
The changed assignment leaves the dialog closed when the button is
pressed.
[Exact source splice and references](verification.json)

All 14 failed methods entered the shared `resetStudy` helper. Each
primary XCTest detail traces to the explicit failure at line 953 when
the Confirm action cannot be tapped. Each detail also records the
failed cleanup attempt through the same helper, its cleanup assertion,
and the reported throw. The direct observed behavior is the missing
confirmation action during synthetic identity review. The
methods stop at that step, so the failures provide evidence for that
interaction. Later draft, link, cancel, End and receipt effects remain
outside this attribution.
[Primary XCTest detail archive](../P0-05-native-full-suite-fallback/terminal/assertion-exports.tar.gz)

The 29-method primary ran for 814.855 seconds. The sealed repeat ran
the same 29 methods and recorded the same 14 failing method IDs. Its
812.266-second summary appears in the final engine outcome. The
selector-free stock control passed all 29 methods on pristine
products. Confirmation and control are sealed command and summary
records. The temporary raw bundles for those runs were removed at
cleanup.
[Sealed observations](../P0-05-native-full-suite-fallback/terminal/sealed-observations.tar.gz) ·
[Bound stock baseline](../P0-05-native-full-suite-fallback/terminal/baseline-binding.json)

The offline verifier checks the exact terminal evidence, frozen source
and successful mutant build, all 29 primary statuses, the 14 raw
failure details and their source frames, and the whole-suite repeat
and stock control. This yields a narrowly scoped behavioral
attribution with zero admitted outcomes and an unset phase score.

```sh
python3 -B evidence/P0-05-native-fallback-assertion-behavior/verify.py --repository .
```

Independent code review and testing were both green on exact revision
`addc6e9bdfc340679d2ff8075645f783ab97db8c`. The tester checked all 56
failure traces and 238 source frames and rejected all 34 private
controls. Initial review and testing found incomplete method, source
trace, simulator and pristine workspace checks. Their original red
receipts remain available with the final verdicts.
[Final review](independent-review.json) · [Final test](independent-test.json) ·
[Initial review](initial-review.json) · [Initial test](initial-test.json)
