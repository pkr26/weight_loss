# Full-suite fallback baseline binding

Run the verifier after the owned engine and wrapper have closed and
written both exit receipts. It checks the direct launcher identity and
the active process list. It replays the retained 29-method XCTest
result, verifies the exact selector-free baseline commands and measured
test interval, and
recomputes the pristine code fingerprint with the pinned MutantKit
implementation. The captured product tree includes the clean clone's
`.xctestrun`. The engine's digest covers product executable code.
[Task acceptance](../../docs/tasks/P0-05-native-fallback-baseline-binding.md) ·
[Capture and launch](../P0-05-native-full-suite-fallback/README.md)

Use the direct closed campaign directory, the reviewed MutantKit source
archive and the pinned executable. Run this command from the repository
root.

```sh
python3 -B evidence/P0-05-native-fallback-baseline-binding/verify.py \
  --run "$fallback_run" --source-archive "$mutantkit_source" --mutantkit "$mutantkit_binary"
```

The cold test reuses authentic stock XCTest and build product bytes
from the earlier campaign with separately created fallback command and
manifest fixtures. A successful cold check supplies no observation
from the live fallback. The binding supplies zero admitted candidate
outcomes and leaves the phase score unset.
