# Independent review: food-draft status probe

**Verdict: GREEN for the bounded native UI test.** The implementer's paired simulator run supports an assertion kill for the selected mutant. Independent testing remains a separate gate.

| Artifact | SHA-256 |
| --- | --- |
| Native UI test source | `e2276d94e0980bf5a5d92d237ae0b6043d4af848a8a76ba3a2019015dce55347` |
| Baseline UI source | `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b` |
| Exact campaign mutant source | `9d65ed5adc69bcd56d1814e00b956c82011c0984f8400b6b0beedfc711f3cc4b` |
| Mutant diff | `bc9d473824cf43692c36490a1221c5b5dad2e5f23b3a8821441c4c041b359af1` |
| Probe README | `098d5424cf1f17180ce290da56f93127f986f1597a4f4f724e369d3399943b70` |

The test creates and keeps a synthetic food draft, saves it for the study session, then edits and keeps it again. It checks the visible retained/saved/retained labels and the opposite label's absence, and verifies the retained draft text on reopening. These actions reflect the underlying synthetic draft behavior and do not read private state. The label checks are meaningful because reporting unsaved edits as session-saved would mislead the study user.

Campaign record `mut_ad36308b37a52b26` and the isolated diff agree: the dirty and saved ternary text branches are swapped, with the same source hashes. The baseline passed the complete test; the mutant log shows six intended label assertion failures across all three transitions. The probe documents separate app binary hashes and checks installed mutant app, runner and test bundle against the build. These results apply to the specified simulator and single mutation; they do not recompute the frozen campaign score or establish real-data persistence, production, or physical-device behavior.
