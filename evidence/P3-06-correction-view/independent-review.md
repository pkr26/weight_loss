# Independent review: fasting correction presentation

**Verdict: GREEN for the bounded standalone presentation.** Independent rendered and adversarial testing remains a separate gate. This does not complete P3-06.

| Artifact | SHA-256 |
| --- | --- |
| `ProductFeatures/Package.swift` | `055418cf3d474e478ee647043c3e5efb0c567f6a5ea22ee362a9b6ba7ad889a5` |
| `ProductFeatures/README.md` | `c9f06576e4fe35fe6f92da5e439b719610541e7aff182bafbc01d583fe5a7983` |
| `FastingHistoryCorrectionView.swift` | `46a413b9fd0990508b92e6af439e4d3a6ce3e52847f55da4bdba389182d0f2fd` |
| English localization | `39f36958b6dcdd2a26efa951b3c5a2c42ddeda0fbd8210f5f9417d77bb9ef829` |
| `CivilDisplayTests.swift` | `8f059a4e11d6c52ec86d93a0c564e7a745d3c83808a8284220ccbd9b315f314b` |

The screen displays current and proposed local Gregorian times in the named zone, preserves and displays seconds and milliseconds, and requires a selected numeric offset even for a single occurrence. It reports an empty candidate list as nonexistent or unsupported and does not silently select a fold occurrence. A proposal callback carries the explicit correction, revision and selected zone/offset provenance; the screen does not claim that a durable save occurred. Validation errors retain the draft. The code uses debounced background resolution and rechecks selections through the resolver.

The revised implementation retains an input snapshot and monotonic generation to invalidate delayed confirmation after observed input or selection changes. A warning becomes sticky for the view lifetime; End is independent of confirmation and is available when **any** session in supplied history is active, including while editing a different completed session. In the final revision End is outside the scrolling content; independent rendered tests must establish its actual reachability at accessibility sizes. The caller must maintain the authoritative clock latch across reconstruction, provide fresh history and revision, obtain a fresh observation, re-resolve zone choices and enforce authorization before a durable commit. The UI cannot detect an ABA change hidden from the supplied revision or establish that its caller's revision is authoritative.

The final revision places the concise clock warning immediately after the title, before the longer explanation, and explains that edits are paused. An earlier warning was partly clipped at the largest accessibility size; its review verdict is superseded. I inspected an author screenshot showing the full revised warning and pinned End together. Independent rendered testing must verify the result, including a completed edit with another active session, as well as stale async results, offset choices, preserved precision and accessible presentation. English is the only supplied language; physical VoiceOver, actual app integration, durable writes, clinical review, real-device behavior and full phase gates remain open.
