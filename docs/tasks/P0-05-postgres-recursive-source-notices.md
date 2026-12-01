# P0-05 PostgreSQL recursive source notices

The lead owns this component. Baseline `377d7e4`. Verify all 28
recursive source outputs and their associated Nix owners. Check the
locked image derivations for the common root-stripping recipe before
reconstructing the canonical NAR hashes from upstream tar archives.
Retain the original download failures and check alternate acquisitions
against the same pinned NAR digests.
[Declared source coordinates](../handoffs/P0-05-postgres-nix-source-coordinates.md)
· [Pinned fetchzip recipe](https://github.com/NixOS/nixpkgs/blob/fb7944c166a3b630f177938e478f0378e64ce108/pkgs/build-support/fetchzip/default.nix#L78-L114)

Check the Plan Filter publisher's alternate archive and the exact
Safeupdate Nix cache object. Retain portable regular notice files from
verified trees. Preserve the exact notice section from each matched
pgTAP README and identify its original file and lines. Treat the tree
and all scripts as data. Complete patched-package licensing and
release notice delivery remain separate.

Obtain separate independent code review and testing on the same
revision. Cover the full locked tree set, fallback sources, corrupt
archive and NAR inputs, malformed paths and changed source or notice
digests.
