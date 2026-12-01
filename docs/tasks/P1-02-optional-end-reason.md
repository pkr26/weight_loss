# P1-02 optional fast-end reason contract

Resolve the safety mismatch discovered in P3: the local session permits ending
without a reason, but the proposed fast.end wire shape requires one. Version
the proposed fixture profile additively so `end_reason` may be absent while a
present value must still be one of the existing allowed reasons. Never invent a
reason or make ending contingent on providing one. Do not accept explicit null
unless the schema explicitly permits it. Retain all previously valid inputs.

Update the shared schema/metadata, canonical synthetic fixture and bundled
fixture parity, Swift DTO/strict decoding, Python contract checks and decision
record coherently under one owner. Explain any source compatibility and profile
version implications; no deployed API or existing real records are claimed.
Review and independently test absent, valid, null, malformed and replay cases
on host/iOS plus canonical fixture parity. This does not implement sync,
authorization, clinical guidance or a usable app timer.
