# P0-07 implementation map browser mutation handoff

The first-party interactive map passed 1,140 DOM checks in Chrome
158.0.8127.89 at a compact viewport. The independent browser campaign
executed all 20 planned replacements at 18 distinct source sites. All 20
failed their intended named assertions. No candidate was omitted or
classified as infrastructure in the completed campaign.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`c6f771336abff6f1b8e24b897c40cdf21971d8d3`. Control runs rejected an absent
browser, viewer error without a failed assertion, invalid JavaScript and
a stale source anchor. The report fingerprints the actual input snapshot.
All 223 Python tests and the structural validator passed independently.
[Browser report](../../evidence/P0-07-browser-map-mutation/report.json) · [Independent results](../../evidence/P0-07-browser-map-mutation/independent-evidence.json)

This browser component covers the checked-in interactive map. The Python
projection renderer, native app and whole-phase gate retain their own
evidence. A new map projection requires fresh input hashes before the final
combined gate.
