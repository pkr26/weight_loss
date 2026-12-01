# P0-05 PostgreSQL Nix store evidence

The lead owns the evidence for the locked Linux ARM64 PostgreSQL 17.6.1.171
image. The prior Syft inventory found 274 Nix scanner rows without license
metadata. Tie those scanner rows to the image's Nix database, identify the
active profile closure, verify registered cache signatures, and record
potential notices actually present in the image. Keep the exact image digests
and published source links.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [Prior inventory](../handoffs/P0-05-supabase-image-license-inventory.md)

Verify the saved archive, selected manifest, config and each compressed layer
against their SHA-256 digests. Inspect layer entries and whiteouts for the Nix
store and its parent path. Read the SQLite database and profile manifests
directly from the verified layer. Use a read-only SQLite connection and
confirm integrity and foreign keys. The registered path list should reconcile
with the shipped store namespace. Start the transitive reference walk from
the linked default profile and its active entries. Report changes to the
store on top of the copied Nix layer as part of the image's final state.

Compare each scanner path and Base16 NAR hash to `ValidPaths`. Read dependency
edges from `Refs`. Keep all registered path counts, including derivation
files. Retain each non-derivation path's stored NAR fields and the references
of active profile paths. Shipped store paths can include outputs, metadata,
source inputs and build instructions.

Verify each registered Ed25519 signature with the two published cache keys.
Following Nix 2.34.6, form the message from protocol version 1, absolute
store path, the algorithm-prefixed Nix32 NAR hash, decimal NAR size and
the comma-joined sorted absolute references. Use semicolons between the
five fields and no newline. Reject controls changing the path, hash, size,
references and key for both signers. Retain the signature check for each
path/key pair and match the two selected public cache records to image rows.
[Publisher key](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/Dockerfile-17#L24-L29)
· [Nix key](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/include/nix/store/globals.hh#L238-L243)
· [Fingerprint](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/path-info.cc#L43-L54)
· [Nix32 encoding](https://github.com/NixOS/nix/blob/2.34.6/src/libutil/base-nix-32.cc#L20-L40)

Hash in-image files and record their store output when the basename is
License, Licence, Copying, Copyright or Notice, optionally followed by a
dot, underscore or hyphen suffix. Preserve any link as a link. Verify the
record with a separate reviewer and a tester working from the exact image and
code revision. Use only read-only extracts and on-host verification.

This component covers path and metadata provenance and identifies notice
candidates. The signed fields omit the deriver. Full per-path NAR content
recomputation, OCI publisher signatures, license terms, any unlocated
notices and Edge dependency attribution remain open.
