# Independent review: draft-resolution message probe

**Verdict: GREEN for the two bounded native behavioral tests.** The implementer's paired simulator probe kills the selected mutant through the intended visible-message assertions; independent execution remains a separate gate.

| Reviewed artifact | SHA-256 |
| --- | --- |
| `Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift` | `c6c74fbda83738dffe145f2fa7b6213b1be941d94012430b2042416f5391ca1c` |
| Baseline `NavigationStudyView.swift` | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| Isolated mutant source | `f7ac0dfd4e4e6ec91492ce89064e75cb7c0e7b7dcf69e354acef7ce13bc7b02a` |
| `mutant.diff` | `45a823441eb4ff1af7a6d3d3c1489cc613f9fe4a1ccec5252f803b8bb2e29c79` |
| Probe `README.md` | `a0ff39d004aec7531ced0660f7ddd058cf98ca8bc49e67e549348efb2e1ec375` |

The food case opens and edits a food draft and triggers a supported History link; the medication case opens and edits a Meds draft and requests mode removal. Each asserts the corresponding user-visible alert message and the absence of the other message, then cancels and checks the draft is retained. The checks describe the displayed draft and synthetic storage boundary, rather than inspecting the implementation's condition.

The reviewed patch changes only the message condition from `== .medication` to `!= .medication`; the alert title condition is unchanged. In the retained implementer logs, both baseline tests pass, and both mutated tests reach their respective alert and fail on the expected and wrong message assertions. The retained paired result bundles and logs support this one-mutant, one-simulator observation. The recorded baseline and mutant binary hashes differ, and the probe records matching installed binary hashes.

This does not recompute the original campaign score or establish production, physical-device, real-medication, or health-data behavior. Exact English copy is appropriate to this English-language prototype; changes to approved copy will require corresponding test review.
