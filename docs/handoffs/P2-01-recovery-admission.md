# P2-01 protected recovery admission

The unintegrated admission component creates bounded protected staging copies
from a cooperatively locked, quiescent guest repository, then validates the
copied store's schema, integrity, workspace and semantic state. Unknown,
partial or active stages are preserved; the component does not delete copies.
Independent [security review](../../evidence/P2-01-recovery-admission/independent-review.md)
and [testing](../../evidence/P2-01-recovery-admission/independent-test.md)
passed for synthetic data, including separate-process contention, crash, source
changes, quotas, forged workspace and semantic corruption.

Copied-byte quotas do not bound all possible SQLite sidecar growth. Real-data
cleanup, retention, erasure fences, actual recovery and physical-device/backup
behavior remain open. No app integration or real-health readiness is claimed.
