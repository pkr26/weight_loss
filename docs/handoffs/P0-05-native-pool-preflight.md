# P0-05 native simulator pool preflight

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `f90f0e2d0fb6d62c68db4b53ac3301612207d7a5`.
MutantKit 1.3.2 discovered 66 unique points across the three declared
Swift application files and skipped none. The frozen XCTest target declares
26 methods. Source drift failed verification. The current plan binds the
source and configuration bytes for this attempt.
[Independent preflight](../../evidence/P0-05-native-pool-preflight/independent-preflight.json)
· [Plan](../../evidence/P0-05-native-pool-preflight/plan.json)

The guards reject missing scratch allocation, a changed tool checksum or
UUID, mismatched source or YAML, and unverified prefixed clones before launch.
The pinned verifier can report compatibility for a test-target change.
The launch check also compares the exact rendered YAML with the reviewed
template and seed. Explicit failure exits cover the host Bash 3.2 behavior.
The positive preflight reached a stubbed launch.
[Independent controls](../../evidence/P0-05-native-pool-preflight/independent-controls.json)
· [Lead controls](../../evidence/P0-05-native-pool-preflight/lead-controls.json)

The complete fresh campaign then launched on the reviewed source and resolved
plan `plan_38b530ef04fdc5f2`. MutantKit reported two ready worker slots with an
owned clone. Distinct simulator destinations, clean execution of all baseline
tests, and all candidate outcomes still require the actual run evidence.
The earlier interrupted attempt remains unscored.
[Launch hashes](../../evidence/P0-05-native-pool-preflight/launch-sha256.txt)
· [Superseded attempt](../../evidence/P0-05-native-superseded/README.md)
