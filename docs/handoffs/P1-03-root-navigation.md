# P1-03 root navigation

The iPhone shell has Today, Explore and Me navigation stacks, with an optional
Meds destination last and Settings accessible from Me and Meds. A selected Meds
tab returns to Today when disabled. The preference uses a local protected store
and fails closed when protection cannot be verified.

Independent [review](../../evidence/P1-03-root-navigation/independent-review.md)
and [tests](../../evidence/P1-03-root-navigation/independent-test.md) passed for
the bounded simulator component: three UI checks and six storage/model checks.
Simulator navigation used a DEBUG-only synthetic preference store; file-operation
tests used an injected verifier. Actual protected persistence, device lock and
backup/restore behavior remain unverified on hardware. P2 still owns canonical
medication preferences and workspace, reset and account lifecycle behavior.
Private content must not be exposed while protected data is unavailable. The full
P1-03 package, accessibility, global Add, deep links, state restoration and
phase gates remain open.
