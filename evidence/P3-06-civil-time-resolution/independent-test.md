# Independent test: local civil-time resolution

Verdict: **GREEN for the bounded, standalone resolver**, after the independent source-review gate. This is not an end-to-end correction interface or persistence test.

Reviewed source SHA-256: `68f6e267b9f3938e31434e39f4f3a02d7090108dff7e0b488d2633f4f3a87224`. Implementer test SHA-256: `28ab4b89a50fd4329083e5014d3b71bc17471c7151eb23954c0d5bce7150a45b`. Independent final test source: `5405533544f546ebb26ca1f25db822584fdb67de615fb071dff5ab231fe2f184`; static zoneinfo fixtures: `67802f5dddf44548914bd22585b376c32150073215b0bdc557efde89576f8cf5`. The separate test sources are retained in `independent-fixtures/`.

A copy of ProductCore received the independent tests; application source was not modified. The full host package suite and full iOS 27.2 iPhone 17e simulator package suite each passed 79 tests (75 existing plus four independent). A follow-up run with an additional abbreviation-collision case passed five independent tests on both host and simulator. The independent Watch simulator Release build succeeded. The task-owned simulator was shut down and deleted after testing.

Commands, from the copied package at `/tmp/p3-local-time-independent/ProductCore`:

- `swift test` and `swift test --filter IndependentCivilTimeTests`.
- `xcodebuild -scheme ProductCore-Package -destination 'platform=iOS Simulator,id=B1AFDBE1-106F-4569-BB83-9198F4E71B7A' -derivedDataPath /tmp/p3-local-time-independent/ios-build -resultBundlePath /tmp/p3-local-time-independent/ios.xcresult -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO test` (the follow-up used `-only-testing:FastingDomainTests/IndependentCivilTimeTests` and a separate result bundle).
- `xcodebuild -scheme FastingDomain -configuration Release -destination 'generic/platform=watchOS Simulator' -derivedDataPath /tmp/p3-local-time-independent/watch-build CODE_SIGNING_ALLOWED=NO build`.
- `xcrun swiftc -typecheck -I /tmp/p3-local-time-independent/ProductCore/.build/out/Products/Debug /tmp/p3-local-time-independent/public-api-negative.swift`: failed as expected because candidate `instant` is fileprivate.

The oracle generated independent expected UTC milliseconds and offsets using Python `zoneinfo` and exact local-to-UTC-to-local roundtrips (host tzdata 2026f). Sixteen fixed cases cover New York's 2024 one-hour fold and gap; Lord Howe's 30-minute fold and gap; Apia's skipped 2011 civil day and surrounding days; Kathmandu's quarter-hour offset; Kolkata and Monrovia historic sub-minute offsets; UTC leap-day and supported civil-year endpoints; and exact milliseconds. Each supported candidate was explicitly selected and confirmed, then checked against the oracle. Empty candidate arrays were treated as **nonexistent or unsupported**, not proof of a DST gap. Invalid Gregorian dates, years outside 1800–2100, malformed fields, unknown zones, unoffered and out-of-range offsets were rejected. Same-input repetition was stable; changing a selected millisecond or zone caused `selectionDoesNotMatchInput`.

A follow-up used `America/Argentina/Ushuaia` and `America/Asuncion`: in the tested environments both advertised the same `GMT-3` abbreviation at the sampled instant while their actual offsets differed. Both resolved to their own offsets and a choice from one identifier could not be confirmed under the other. Abbreviations are platform/tzdata dependent; the test prints the values and does not assume all future versions retain that collision.

The timed New York fold scan took approximately 0.029 s on host and 0.086 s in the full simulator run; a later simulator run measured 0.022 s. These are individual observations under differing conditions, not an iPhone latency or UI responsiveness guarantee. Both resolution and confirmation re-scan and should run off the UI thread with appropriate cancellation/debouncing in the future UI.

Limits: supported offsets are only -89,999 through +93,599 seconds and civil years 1800–2100. No real time-zone rules update was induced, so the version-change failure path was reviewed but not dynamically verified. Results depend on platform time-zone data; the oracle does not prove every historical/future zone or more-than-two-candidate case. No UI, correction save, clock-review clearance, physical-device performance, VoiceOver or clinical behavior was tested.
