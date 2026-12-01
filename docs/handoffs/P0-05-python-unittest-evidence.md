# P0-05 Python unittest evidence handoff

The Python mutation runner now obtains a structured result per unittest
subprocess. It leaves discovery, fixture and zero-test outcomes unresolved,
and requires each candidate to execute the same number of methods with the
same method skip count as its baseline. Failures inside an actual test
method still qualify as behavioral failures. The phase gate rechecks these
receipts. The active Python plans fingerprint the observer and include its
source in the mutation scope.

Initial independent review found that text output could confuse fixture
errors with method errors. Structured observation fixes that. Further review
found that suite-level skips and subtest skips count differently. Final
[paired verdicts](../../evidence/P0-05-python-unittest-evidence/independent-verdicts.md)
passed on the same commit.

The previous four discovery-only results need real CLI entrypoint evidence
and a refreshed Python run. The native campaign proceeds on its own frozen
inputs. No product feature, storage schema or deployment changed.
