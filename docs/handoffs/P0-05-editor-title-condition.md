# P0-05 editor-title condition mutation

The reviewed food/Meds editor-heading test was run against exact campaign
mutant `mut_6d32aec2e61de7ac`, which inverts the heading condition.
Independent [review](../../evidence/P0-05-editor-title-condition/independent-review.md)
and [testing](../../evidence/P0-05-editor-title-condition/independent-test.md)
passed. The baseline passed and the mutant failed all four intended heading
assertions. The tester verified installed app and test bundle hashes after
clean installations.

This targeted kill is from a later test revision. The original campaign report
is unchanged and the full P0 phase gate remains open.
