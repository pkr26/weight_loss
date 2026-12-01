# P0-05 PostgreSQL cached derivation verification

The lead owns this component. Baseline `9bed168`. Use the 25 exact
NixOS cache descriptors independently verified by the missing derivation
survey. Verify each Ed25519 fingerprint with the official Nix cache
key, then retrieve its exact compressed object and preserve the request
result. Check the compressed hash and size, canonical root-file NAR,
signed NAR digest and size, text content address and exact store path.
Associate each recipe with its registered scanner owner outputs.
[Cache survey](../handoffs/P0-05-postgres-missing-derivations.md)
· [Pinned public key](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/include/nix/store/globals.hh#L238-L243)
· [Pinned signature fingerprint](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/path-info.cc#L43-L54)
· [Pinned store path](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/store-dir-config.cc#L72-L147)
· [Pinned derivation references](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/derivations.cc#L109-L125)

Read all downloaded objects as data. Preserve all cache misses in the
survey evidence. Obtain independent code review and testing on the same
revision. Include signed-field, bounds, address, archive and owner-output
negative controls. Broader dependency and license attribution remains
subject to exact source evidence.
