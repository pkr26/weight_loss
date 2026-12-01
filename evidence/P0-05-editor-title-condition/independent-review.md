# Independent review: editor-title condition probe

**Verdict: GREEN for the bounded probe.** The implementer's simulator run supports an assertion kill for the selected condition-inversion mutant; independent testing remains a separate gate.

| Artifact | SHA-256 |
| --- | --- |
| Native UI test source | `af70613ecc64dc3802749e4a876e5bb104f10169bfa25dab62f8bf5dcdc33bfe` |
| Baseline UI source | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| Exact campaign mutant source | `a0b2546b5e4bdcde13f248faa80b7f2bf972e4ddeeb577b9f9be66acf9916a81` |
| Mutant diff | `8e11a3b1f233eda917743a8821bc0a7ef13b5b005e5ff6939439b5df22e59126` |
| Probe README | `86b0c4a3d0b76bff1254b09788639e474d51995741ae41f2db19fc34c95d0e7e` |

The original campaign record and isolated diff agree that `mut_6d32aec2e61de7ac` changes the editor-heading comparison from equality to inequality while retaining the strings. The existing native test opens both synthetic editors and checks the visible expected and wrong headings. The matching baseline source and test hashes passed in the immediately preceding editor-title probe and are explicitly reused here.

The isolated mutant run reached both editors and failed all four intended heading assertions. The evidence records distinct app binaries and matching installed mutant app, runner and test-bundle hashes. These findings apply to one selected mutant and the specified simulator; they do not recalculate the frozen campaign score or establish physical-device, production, or real-health-data behavior.
