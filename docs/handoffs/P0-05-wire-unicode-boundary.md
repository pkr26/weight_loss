# P0-05 wire JSON Unicode boundary regression

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`f72a5c0598b4f30b811fe2a2b14b413345a940af`. The clean parser rejected a lone
escaped U+DFFF with the sanitized `invalid JSON string` diagnostic and
preserved U+10FFFF from a valid surrogate pair. The former upper-bound
mutant admitted the unpaired escape and failed the new assertion.

The full validator-source campaign recorded 138 of 138 behavioral kills
with matching 50-test receipts and no skips, invalid or infrastructure
results. All 243 ordinary tests and 19 synthetic contract fixtures passed.
The parser and contract files retain their prior bytes. Whole-phase mutation
qualification remains pending.
[Raw results](../../evidence/P0-05-wire-unicode-boundary/results.json)
[Independent verification](../../evidence/P0-05-wire-unicode-boundary/independent-test.json)
