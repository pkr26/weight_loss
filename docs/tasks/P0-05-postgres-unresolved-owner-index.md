# P0-05 PostgreSQL unresolved owner output index

The lead owns this component. Baseline `010dcd3`. Index the declared
outputs from the locked image recipes and the 77 authenticated cached
recipes. Compare them against the actual registered paths for the 144
scanner owners without a registered deriver and 34 owners whose
registered recipe is still absent. Preserve unmatched owners and any
unreadable recipes.
[Original source inventory](../handoffs/P0-05-postgres-nix-source-coordinates.md)
· [Authenticated recipe closure](../handoffs/P0-05-postgres-resolved-cache-sources.md)

An output match records an observed recipe candidate. Preserve the
actual registry association, exact recipe bytes and any ambiguity.
Obtain separate independent code review and testing on the same final
revision. Include unresolved owner scope, skipped or malformed terms,
multi-output and overlapping recipe controls.
