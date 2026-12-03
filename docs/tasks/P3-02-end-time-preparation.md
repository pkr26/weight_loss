# P3-02 prepare an End request with clock review

`P3-02-end-time-preparation` starts at `efa9289` under D048. The lead owns
the fasting domain change. Separate code review and testing use its final
revision. The work contributes to `fasting.end`.

Prepare an End request for the exact active session supplied by the caller.
Use the existing clock latch and end rules. A current and valid observation
can form the canonical end payload. A missing, mismatched, backward, latched
or unusable observation leaves the stop request available for time review
without assigning an end time. Build clock evidence for the specific session
and return any newly latched warning so the caller can retain it. Preserve the
supplied optional reason and the original request across retries.
[Fasting contract](../architecture.md#61-fasting)
· [Missing-policy action gate](../handoffs/P3-01-missing-policy-action-gate.md)

Own the FastingDomain values and tests, this brief, handoff, evidence and
coordinated ledgers. Verify active identity and clock binding, explicit
time review, an optional reason and completed session rejection. No data
migration or clinical configuration is required. Native presentation, a
transactional expected-revision writer and durable review state retain their
own acceptance work.
