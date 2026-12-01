# Independent review: draft-message branch swap

**Verdict: GREEN for the bounded probe.** The implementer's simulator run supports an assertion kill for the selected branch-swap mutant; independent execution is a separate gate.

| Artifact | SHA-256 |
| --- | --- |
| Native UI test source | `c6c74fbda83738dffe145f2fa7b6213b1be941d94012430b2042416f5391ca1c` |
| Baseline UI source | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| Exact campaign mutant source | `e1b395e10960b73cb812b4cf9de907d8048c29164364809f420f84a9799e97e2` |
| Mutant diff | `bca5be1a9c5c5f74135d50b213dcc65a431cdaa0500c4241d142ffff4da8ba11` |
| Probe README | `1fbf7506842633d2c0e7ead27e38c1fb9d8fc57bc277146af96110dd2bcf06a4` |

The campaign record identifies `mut_6aea7c93908bca3b` as the message ternary branch swap, and its recorded before/after hashes agree with this probe. The reviewed patch swaps only the displayed food and Meds messages, retaining the condition and alert title. Existing native tests open each real synthetic-draft alert, assert the appropriate visible message and absence of the other, cancel, and verify retained draft text.

The matching baseline source and test hashes passed both tests in the immediately preceding probe; the baseline was reused rather than rerun. The branch-swap log shows both mutated cases reached the alert and failed the expected-message and wrong-category assertions. The documented mutant and baseline binary hashes differ, with installed binary checks recorded. This supports a kill in this selected simulator probe only; it is not a new full-campaign score, physical-device result, or production health-data claim.
