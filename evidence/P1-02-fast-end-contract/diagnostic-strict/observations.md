# Pre-fix strict raw ingress diagnostic

2026-11-29; independent tester `/root/tester`. Tested FastEndCommand.swift SHA-256
`debe8f0ad382449fbb9f60e5ef236a07bc4e4307a243ca222ef66074a7428970`,
Python validator SHA-256
`b4ef9877c3ede4db309d60dfd775eedfa23b89260cc36b2bbea24a4a53d8c8ad` and
proposed v0.3.0 fixtures. This revision is not green.

Across 168 raw JSON inputs, Swift and Python's strict raw parser plus fast-end
object schema agreed on final command acceptance, including duplicates,
escaped-equivalent keys, surrogate-pair duplicate keys, overflow and invalid
UTF-8. The duplicate acceptance discrepancy in the earlier diagnostic was
closed. Generic and forged decoder bypass tests passed. Independent tests
failed because an unsupported end_reason caused Swift's error description to
include attacker-supplied text. Tests log only whether the diagnostic leaked,
not the actual error.

Python's raw parser accepts scalar-distinct `é` and `e` plus combining acute
as distinct names. Swift's scanner reported them as duplicate because
Set<String> uses canonical-equivalence equality. Both rejected the command at
its eventual boundary because these were unknown payload fields; the raw
member-name rule still differed. Deeply nested arrays in revision were rejected
by Python schema and Swift; Swift's separate decoder bound rejects the larger
examples before schema validation. Cases, manifest, generator, independent test
and output are retained for exact reproduction.
