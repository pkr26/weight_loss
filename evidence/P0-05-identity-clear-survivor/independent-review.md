# Independent review: identity-clear survivor probe

**Verdict: GREEN for the bounded UI test addition. The targeted mutant survived the reported probe.** This verdict does not mark the mutation killed or modify the frozen campaign score. Independent test execution is a separate gate.

## Reviewed revision

| Artifact | SHA-256 |
| --- | --- |
| `Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift` | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| `Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift` | `c0b8fedafcfeaacd3501c536bcb35ee7a77da01562a5fed1c1e70a64b33e9c17` |
| Isolated mutant `NavigationStudyView.swift` | `011dd35b7f37e1d7fbcebbcba392ae271ec52685da267b1597faf5287f1f8999` |

The isolated source diff changes only the assignment in `confirmIdentityClear` from `false` to `true`. The same UI test source was used in both builds. The reported baseline and mutant app binary hashes are respectively `818c3dcf56ca096112458fe21ed599cba9fb6a6bbbf0bc9a35c4c90b39e0ac07` and `573b606e4512cf0c7275af67c11b2691a40c860f789cce536fa2dcce5fdcf338`.

The test exercises visible behavior through the native UI: it confirms a synthetic identity clear, opens the supported History link, verifies navigation and the selected tab, checks that the synthetic draft is absent, and opens and cancels the review again. It does not assert the private state variable. These are meaningful behavioral checks, although they cover only the exercised sequence and the study prototype.

The implementer's separate baseline and exact-mutant simulator runs each passed the selected test. The retained logs, result bundles, and diff are in this evidence directory. This observation means the mutant survived this particular probe; it does not establish global equivalence or rule out a difference on another interaction, timing, or platform. SwiftUI's dialog dismissal and this view's binding setter are a plausible explanation for the observed result, not independently traced proof of the runtime sequence. No physical-device, production-identity, or real-health-data behavior is established here.
