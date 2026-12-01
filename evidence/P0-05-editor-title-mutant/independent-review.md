# Independent review: editor-title mutation probe

**Verdict: GREEN for the bounded native UI test.** The implementer's paired simulator run supports an assertion kill for the selected mutant. Independent testing remains a separate gate.

| Artifact | SHA-256 |
| --- | --- |
| Native UI test source | `af70613ecc64dc3802749e4a876e5bb104f10169bfa25dab62f8bf5dcdc33bfe` |
| Baseline UI source | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| Exact campaign mutant source | `d7c0de6a0f9b71b9c200050723f6ab13687e30cd4932d7ec2f5c336b8791afac` |
| Mutant diff | `bee081cf27fd813830577ea9af48de91eeea8c4b6e12cfdb3be229ccf7814dec` |
| Probe README | `05bd5b127376dc7ef8bd1c57e29f0684786aa29f5eda2e39f8779d81d3fb6462` |

The test opens both synthetic editors through their visible controls, checks each heading and the absence of the other, enters synthetic text and completes navigation. It asserts user-visible identity rather than private state; an incorrectly named editor could mislead a study participant. The original campaign record and isolated diff agree that `mut_46a997fbcc15ae21` swaps only the two editor heading branches.

The baseline passed the test. The mutant log shows both editor flows were reached, and each produced the intended expected/wrong-heading assertion failures. The probe records different app binary hashes and matching installed mutant app, runner and test-bundle hashes. This is evidence for one mutant on the specified simulator, not a recalculated full campaign score, physical-device result, or production health-data claim.
