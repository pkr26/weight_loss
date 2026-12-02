# P0-05 PostgreSQL dependency source recipe verification

The lead owns this component. Baseline `a56cb23`. Replay the four-owner
survey against the exact image. Authenticate each of the four source recipe
descriptors and four published fixed-output descriptors with the pinned
NixOS Ed25519 key. Bind each fetched recipe to its expected compressed,
NAR, text and reference identities and confirm the declared `out` path and
fixed hash against the corresponding signed source fingerprint. Keep the
Keyutils flat content hash separate from its signed NAR hash.

Preserve the original empty registry fields, published deriver hints and
any transport or verification failures. Source files, recursive tree
bytes, notice attribution and installed builds have separate evidence.
Obtain independent code review and testing on the same final revision.
Include digest, signature, reference, origin, output-label, transport and
source-owner binding negatives. [Accepted source survey](../handoffs/P0-05-postgres-dependency-owner-sources.md)
