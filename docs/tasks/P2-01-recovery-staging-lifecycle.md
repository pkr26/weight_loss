# P2-01 protected recovery staging lifecycle

Build the next small, independently testable ProductData foundation for
protected recovery/snapshot staging, initially exercised with synthetic data
only. The existing synthetic store deliberately retains preflight copies until
process exit and is not approved for health data. Define and implement a
versioned, app-private Complete-protected, backup-excluded staging area with
unique owned directories, explicit lifecycle and cooperating-process locking.
Never follow symlinks or delete unfamiliar files, directories or active copies.
After a prior owner exits, only a known, fully verified owned synthetic staging
area may be removed under the relevant lock; preserve unknown or partial state
and report a generic error. Do not delete the only recovery copy or claim an
automatic health-data recovery policy.

Ensure files are protected/excluded before sensitive contents could be copied,
that a crash or I/O failure leaves a detectable recoverable state, and that no
cloud/app-group or production health-data use is enabled. Use DEBUG-only
isolated synthetic verification seams where simulator protection attributes
are unavailable; no release bypass. Test real separate-process contention,
termination and later cleanup, malicious path/symlink/unknown-file cases,
protection or backup verification failures and rollback/preservation.
Independent security review then separate testing required. Physical-device
file protection, actual backup/restore and production recovery remain open.
