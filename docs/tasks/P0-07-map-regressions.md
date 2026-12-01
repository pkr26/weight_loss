# P0-07 implementation map regressions

LEAD owns `scripts/render_implementation_map.py` and renderer tests. SYSTEM
reviews and QA independently tests the same snapshot. Preserve the map's
canonical screen, package and security links and derive status from the
existing files.

Prove the renderer rejects missing or duplicated data slots, protects the
inline JSON boundary, preserves Unicode and enforces the 1 MB output bound.
Keep the original HTML intact on validation failure. Exercise screen ranges,
new unmapped screens and the actual repository projection. The map reports
planning and implementation evidence from the registry. No product migration.
