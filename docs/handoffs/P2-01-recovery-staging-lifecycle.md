# P2-01 synthetic recovery staging lifecycle

The bounded staging scaffold uses protected, backup-excluded synthetic
directories, process-lifetime leases and strict owned-file cleanup. The
[independent security review](../../evidence/P2-01-recovery-staging-lifecycle/independent-review.md)
and [test](../../evidence/P2-01-recovery-staging-lifecycle/independent-test.md)
passed, including separate-process crash, contention, partial state and link
cases. Backup-exclusion inheritance differed between host and simulator; the
result and initially failed diagnostic are retained in the evidence.

Release exposes no synthetic staging/cleanup API. This scaffold is not a
production recovery or retention policy; actual health-data recovery, backup
and physical-device protection remain open.
