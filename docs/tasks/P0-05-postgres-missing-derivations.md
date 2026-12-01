# P0-05 PostgreSQL missing derivation cache lookup

The lead owns this component. Baseline `f6e931f`. The locked PostgreSQL
image registers 72 active scanner owners whose derivation files are
absent from the image. Group those owners by exact derivation path and
query the public NixOS and Supabase PostgreSQL caches for each path.
Keep every attempted lookup and its response, including denials and
transport failures. Include an existing public object on each origin
as a positive control.
[Source coordinate evidence](../handoffs/P0-05-postgres-nix-source-coordinates.md)
· [Pinned Supabase cache configuration](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/Dockerfile-17#L24-L29)
· [Pinned Nix cache reader](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/nar-info.cc)

Bind metadata to the requested store path before recording any
candidate as available. A cache hit is a candidate for later recipe
verification. Obtain separate independent code review and testing on
the same revision. Include exact inventory, HTTP status, response bounds
and mismatched descriptor controls.
