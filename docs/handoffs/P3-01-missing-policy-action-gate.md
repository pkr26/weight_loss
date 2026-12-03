# P3-01 action availability while fasting policy awaits review

Starting, changing a target and other fasting actions that require qualified
review stay unavailable while O002 is open. Manual non-fasting tools stay
available. End identifies the active session in the supplied workspace history.
An unavailable history has a distinct outcome from a known empty history.
[Action policy](../../frontend/Packages/ProductCore/Sources/FastingDomain/FastingActionPolicy.swift)
· [O002 preparation](../../Resources/Clinical/availability.preparation.v1.json)

Separate code review and testing approved
`c3b267a323461add3a1b0c701fb4a0c5709bfde9`. ProductCore passed 84 host tests.
Three additional tests passed and detected two deliberate faults, including
gating End on policy approval.
[Implementation checks](../../evidence/P3-01-missing-policy-action-gate/implementation-checks.json)
· [Code review](../../evidence/P3-01-missing-policy-action-gate/independent-review.json)
· [Independent test](../../evidence/P3-01-missing-policy-action-gate/independent-test.json)

Native callers need a current history covering the active session and must
recheck identity when accepting its command. Qualified policy, actual End
processing and app integration remain separate. There is no data migration.
[Execution sequence](../phase-execution.md)
