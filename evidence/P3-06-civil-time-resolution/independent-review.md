# Independent review: local civil-time resolution

**Verdict: GREEN for this bounded pure resolver.** Independent testing remains a separate gate. The correction UI and P3-06 are not complete on this evidence.

| Artifact | SHA-256 |
| --- | --- |
| `LocalCivilTimeResolution.swift` | `68f6e267b9f3938e31434e39f4f3a02d7090108dff7e0b488d2633f4f3a87224` |
| `LocalCivilTimeResolutionTests.swift` | `28ab4b89a50fd4329083e5014d3b71bc17471c7151eb23954c0d5bce7150a45b` |
| `LocalCivilTimeResolution.md` | `93fcaa2a4dbba3f8bf0b5c2093b678d9dfef475cf6f2b858a965a675ae506df6` |

The resolver validates Gregorian input and exhaustively checks each supported integer-second offset, with checked instant arithmetic, actual timezone offset and matching wall-clock fields. It requires an explicit offered-offset selection even for one candidate; confirmation checks that the input and zone remain the same, re-resolves the complete supported candidate set, and compares the reported rules version. This avoids silently choosing a fold occurrence or normalizing a gap. In particular, it does not rely on Foundation's first/last match alone for non-hour transitions.

The year and offset bounds are explicit product limits. An empty candidate set means nonexistent **or unsupported** and must not be presented as a proven gap; the list must not be represented as globally exhaustive. Rules-version equality is a best-effort check, not a durable tzdb fingerprint or rollback guarantee. A future UI must display choices with precise offsets, reject stale selections, re-resolve before commit, enforce the real clock-review latch and preserve safe stopping. The scan must run off the UI thread and be debounced; no responsiveness or device guarantee follows from simulator timings.

There is no localized civil-time entry UI, persistence, revision/ABA protection, clinical recommendation, physical VoiceOver evidence, or correction commit integration in this component.
