# P0-05 Edge V8 source notices

Capture nine original notice files from the pinned Rusty V8 wrapper, V8
engine, ICU, libc++, libc++abi and Abseil source repositories. Verify the
Rusty V8 `.gitmodules` blob and five gitlinks against its pinned Git tree.
Match each source commit to the reported tree. Reconstruct the available
tree objects and verify notice byte lengths, Git blob identities and
SHA-256 digests. Preserve the raw provider responses and notice bytes for
a local replay.
[Pinned Rusty V8 gitlinks](https://github.com/supabase/rusty_v8/blob/57d783ad71294f2677394e2aaf2db1ae162c16d0/.gitmodules)
· [Git object format](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
· [Gitiles API](https://gerrit.googlesource.com/gitiles/+/HEAD/Documentation/api-reference.md)

Associate the six source families with positive evidence from the same
locked Edge executable. Use the Rust DWARF witness for the wrapper and
the native V8 archive matches for the other five families. Keep the V8
supplementary Sun notices identified as upstream source notices. These
sources leave the linked membership of individual third-party materials,
notice delivery in the OCI image and publisher-signed provenance open.
[Reviewed Rust evidence](../handoffs/P0-05-edge-rust-linkage.md)
· [Reviewed V8 code correspondence](../handoffs/P0-05-edge-v8-archive.md)

Require independent review and testing on the same exact revision. Replay
locally, check original notice bytes against their source records, and
reject changed notices, source entries or prior evidence. Preserve any
remaining attribution or distribution gaps for P0-05.
