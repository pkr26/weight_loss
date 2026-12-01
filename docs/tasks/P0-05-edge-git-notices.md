# P0-05 Edge Cargo Git checkout notices

Account for the remaining two repository-level Cargo Git witnesses in
the locked ARM64 executable. Use the approved DWARF report and pinned
Cargo.lock to identify the exact `eszip` and `deno_core` forks and full
Git revisions. Preserve the witnessed file and line, the matching
source manifest versions and declarations, and the exact repository
notice bytes. The Rusty V8 notice has separate reviewed evidence.
[Approved Rust witnesses](../handoffs/P0-05-edge-rust-linkage.md)
· [Rusty V8 notices](../handoffs/P0-05-edge-v8-notices.md)

Verify raw Git commit and tree identities, retained file blob digests,
and the source path and line recorded in the executable witness. Match
the four Cargo candidate manifests against the lock and record the
root notice associated with each repository. Keep repository-level
code witnesses distinct from individual runtime crate linkage.
[Git object format](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)

Require independent review and testing on the same exact revision. Replay
the complete report, corroborate source and notice bytes at the pinned
revisions, and reject altered source inputs or witness paths. Complete
linked membership, image-delivered notices and publisher signature
verification remain open.
