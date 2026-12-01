# P0-05 Upstream notices for Edge registry archive gaps

Account for all 56 positively witnessed registry packages whose published
archives lacked a regular file matching the notice search. Use the
recorded publisher repository and Git revision where available. For a
package with incomplete metadata, require byte correspondence between
the checksum-verified archive and a specific candidate source tree and
preserve each unmatched path.
[Reviewed archive inventory](../handoffs/P0-05-edge-registry-notices.md)
· [Cargo packaged VCS metadata](https://doc.rust-lang.org/cargo/commands/cargo-package.html#cargo_vcs_infojson-format)

Verify pinned source commit records, Git tree parent links, fetched
source manifest and notice bytes, and the resolved Cargo version and
license declaration. Record all named notice candidates in the checked
package and ancestor directories. Preserve source revisions that cannot
be retrieved and directories that cannot be verified. Record pointers
to inline license or copyright markers in the archived Rust sources and
README files as further evidence.
[Git object encoding](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
· [GitHub tree API](https://docs.github.com/en/rest/git/trees)

Obtain separate independent review and testing on the exact same
revision. Replay the whole packet, check available source and archive
bytes and test changed evidence. Exact source notice candidates and
inline markers keep complete linked membership, image notice delivery,
corresponding-source obligations and publisher signatures open.
