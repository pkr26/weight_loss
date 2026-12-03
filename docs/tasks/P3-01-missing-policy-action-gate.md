# P3-01 action availability while fasting policy awaits review

`P3-01-missing-policy-action-gate` begins at `d5025eb` under D048. The lead
implements the unreviewed-policy fallback. Separate code review and testing
use its final revision. This component contributes to `safety.eligibility`.

When the qualified O002 approval is absent, starting or changing a fasting
target, recommendations, plans, fasting reminders and restriction-focused
challenges are unavailable. End remains available for the identified active
session. Manual non-fasting tools stay available. The component uses the
existing immutable, workspace-scoped history and distinguishes missing history
from an available history with no active record.
[Time and safety specification](../architecture.md#61-fasting)
· [Preparation availability contract](../../Resources/Clinical/availability.preparation.v1.json)

Own the FastingDomain policy and tests, this brief, handoff, evidence and
coordinated ledgers. Verify safe action selection for empty, unavailable,
active and completed history. The fallback requires no policy loader, clinical
formula, data migration or write authorization. Qualified policy evaluation,
native routing and actual command acceptance are separate components.
