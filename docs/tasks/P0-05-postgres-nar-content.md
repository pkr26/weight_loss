# P0-05 PostgreSQL image Nix content hashes

The lead owns this component. Baseline `db7d61c`. Recompute the Nix
archive (NAR) byte digest and size for the 830 registered non-derivation
store paths. The included scope covers all 245 active profile outputs and
all 274 scanner rows. Compare the initial Nix layer and the final image
trees with their registered values. Report differences and their actual
layer paths. Keep the 5,847 registered derivation files outside this hash
scope. [Image identity and prior metadata](../handoffs/P0-05-postgres-nix-closure.md)

Use the retained byte-locked OCI archive. Verify its manifest, config,
ordered layers and input index. Process only directory, regular file and
literal symlink records for the Nix store. Reject unmodeled overlays and
whiteouts that affect the store. Serialize NAR fields in byte order with
eight-byte alignment and the Linux owner executable bit. Never follow or
extract image symlinks, execute bundled code, or emit file contents.
[Nix 2.34.6 format](https://github.com/NixOS/nix/blob/2.34.6/doc/manual/source/protocols/nix-archive/index.md)
· [Nix Linux file metadata](https://github.com/NixOS/nix/blob/2.34.6/src/libutil/posix-source-accessor.cc#L90-L115)

Obtain separate code review and testing on the same revision. Check the
actual image results and known format controls for byte order, padding,
executability, layered symlinks, changed input and unsupported tree
changes. Registered content correspondence supports the license audit.
Complete attribution, delivered notices and publisher authentication have
separate evidence requirements.
