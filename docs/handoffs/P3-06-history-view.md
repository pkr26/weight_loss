# P3-06 standalone fasting history view

The standalone history view displays caller-supplied sessions newest first and
opens the reviewed correction view for the selected session. It carries the
clock warning and requests End for the current active session. It blocks stale
selection and proposals when relevant inputs change. Independent
[review](../../evidence/P3-06-history-view/independent-review.md) and
[testing](../../evidence/P3-06-history-view/independent-test.md) passed.
The independent suite passed 11 simulator UI tests and nine host and iOS package
tests; the iOS Release build passed. Large-text screenshots and End routing were
checked after fixing a conflicting accessibility identifier.

This is a standalone view using supplied data and callbacks. The caller must
revalidate authorization, current session identity and revision at commit; no
durable save or app integration is established. Physical VoiceOver, actual
Reduce Motion and full localization remain open.
