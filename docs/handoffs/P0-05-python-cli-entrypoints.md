# P0-05 Python CLI entrypoints handoff

The new tests exercise ordinary import with unrelated CLI arguments and
explicit help for the contract validator, doctor, mutation runner and phase
gate. The isolated discovery fixture keeps the other tests available if a
script accidentally enters its CLI on import. Dedicated probe subprocesses
run in fixture setup so spawn failure, timeout and signal termination remain
infrastructure failures.

Independent code review by `/root/execution_review` and independent testing
by `/root/native_audit` were green on
`8a123a87874bbc27caa5f9a1899fb38b73469d86`. All 220 Python tests passed
independently. Each current version of the four original guard inversions
completed the full associated suite and failed exactly the two intended
import and usage assertions. Each matched its clean baseline method count,
with zero skipped methods or fixture failures. Independent control fixtures
also ruled out classifying missing interpreter, timeout and SIGTERM as kills.
[Implementation results](../../evidence/P0-05-python-cli-entrypoints/implementation-results.json)

These are four new targeted behavioral outcomes. The historical report
remains unchanged. Fresh full Python and native evidence and the mixed P0
result are still due.
