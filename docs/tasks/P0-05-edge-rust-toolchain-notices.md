# P0-05 Edge Rust toolchain source and notices

Bind the six positive Rust toolchain source path groups to the exact
Rust 1.82.0 source release. Verify the release manifest bytes, compiler
commit and compressed source archive checksum. Use the archive's own
version and commit markers. Check one source file and line and the
recorded executable address range for each witnessed group.
[Approved Rust witnesses](../handoffs/P0-05-edge-rust-linkage.md)
· [Rust release manifest](https://static.rust-lang.org/dist/channel-rust-1.82.0.toml)

Verify raw Rust, backtrace and stdarch Git commit objects and the
retained tree ancestry. Bind the two submodule revisions through Rust's
Git entries and `.gitmodules`. Match the selected files and notices in
the source archive to their Git blob identities. Preserve exact notice
bytes, Cargo declarations and additional archive notice paths outside
the witnessed library scope.
[Pinned source packaging recipe](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/src/bootstrap/src/core/build_steps/dist.rs#L908-L944)
· [Pinned Rust Git submodules](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/.gitmodules)

Require separate independent review and testing on the exact revision.
Replay the report and test changed inputs, source identities and paths.
The report covers source correspondence and notices for the six
witnesses. Additional toolchain dependencies, image-delivered notices
and publisher signature verification remain open.
