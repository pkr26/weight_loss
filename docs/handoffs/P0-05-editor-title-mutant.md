# P0-05 editor-title swap mutation

The native UI test checks that the food and Meds editors each show their own
heading and not the other editor's heading. Independent
[review](../../evidence/P0-05-editor-title-mutant/independent-review.md) and
[testing](../../evidence/P0-05-editor-title-mutant/independent-test.md) passed.
The baseline passed and the exact campaign mutant `mut_46a997fbcc15ae21`
failed the intended heading assertions in both editors. The tester verified
the installed app and runner binaries, and adjacent regressions passed.

This targeted kill is from a later test revision. The original campaign report
is unchanged and the full P0 phase gate remains open.
