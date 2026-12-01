# P1-02 domain quantities

ProductCore provides dimension-typed decimal quantities with the ten documented
canonical units. The primitive preserves missing values separately from zero,
rejects mismatched units and normalizes supported decimal values to six places.
Independent review and testing passed, including 10,000 values compared with
a Python Decimal oracle. [Review](../../evidence/P1-02-domain-quantities/independent-review.json) · [Test evidence](../../evidence/P1-02-domain-quantities/independent-test.txt)

Metric-specific ranges, conversions, arithmetic, provenance and a shared
quantity schema remain open. In particular, glucose and ketone conversions
require metric-specific validation despite sharing a canonical unit.
