# Current implementation map projection

The renderer refreshed the embedded backlog data for P0-05 and P0-06.
The phase states and HTML outside the data slot match the earlier
projection. A second render produces identical bytes. The map reports
P0 as blocked and shows the phase, package and verification registries
from the canonical files. [Projection](projection.json) ·
[Task acceptance](../../docs/tasks/P0-07-current-map-projection.md)

The renderer's seven tests passed and established 21 of 21 mutation
kills. Chrome 158.0.8127.89 completed 1,140 baseline assertions and
established 20 of 20 browser mutation kills. Both reports retain the
complete candidate inventories and exact input hashes. They record
zero survivors, invalid outcomes, timeouts and infrastructure failures.
The current whole-phase score remains unset.
[Renderer report](renderer-mutations.json) · [Browser report](browser-mutations.json)

Run both pinned component plans from the repository root. Use a separate
directory for fresh reports.

```sh
python3 -B scripts/render_implementation_map.py
python3 -B scripts/mutation_test.py --plan config/mutation-plan.P0-map.json \
  --jobs 1 --timeout 60 --output "$map_replay/renderer-mutations.json"
python3 -B scripts/tests/check_implementation_map_browser.py --mutations \
  --output "$map_replay/browser-mutations.json"
```
