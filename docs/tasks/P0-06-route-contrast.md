# P0-06 contrast on the native study routes

Measure native Release captures on iPhone 17e with standard text in
system Light and Dark, with standard and increased contrast. Also
measure the Light configuration with Increase Contrast, Bold Text
and Differentiate Without Color enabled. Verify actual system settings
and the app's effective text accessibility traits. Restore any guest
Settings switches changed by the combined case.
[Study protocol](../reviews/P0-06-prototype-protocol.md)

The samples cover the End label and outcome, Food action and draft
controls, History explanation and return-to-End action, and the text
that separates unavailable data from an explicitly recorded zero. The
Add symbol is assessed as an icon-only control. With and without the
color differentiation setting, the two Data Status states must still
explain the difference in words.

Convert exported PNGs to 8-bit sRGB. The pixel region is derived from
the corresponding native element frame after confirming the screenshot
scale. Inset button regions to exclude their edges. Count repeated
opaque pixels whose four neighboring pixels match. The resulting
background must dominate the region and the glyph must have a distinct
repeated solid color. Review the reported locations in the source images
to confirm they belong to the intended glyph and adjacent fill. The
replay rejects missing or ambiguous samples. Compare the unrounded
ratio to 4.5:1 for normal text and 3:1 for the Add symbol.
[W3C text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [W3C non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

The first normal Light capture measured white End text on `#FF383C`
at 3.57:1 and the four blue action labels on `#E9E9EB` at 2.90:1.
The app now uses a tested darker End tint and applies its existing
adaptive primary tint to bordered action groups. The original and
scratch-adjusted samples are retained for comparison.
[Initial measurements](../../evidence/P0-06-route-contrast/initial-light-measurements.json)

Run the [replay](../../evidence/P0-06-route-contrast/replay.sh) from the
repository root with a private output directory, exact revision,
`light` or `dark`, and `normal`, `increased` or `combined`. The script
creates and disposes of its owned simulator, retains actual screenshots,
geometry and effective settings, and exits nonzero for a failed UI check
or an out-of-range contrast sample. Test instrumentation is appended in
a fresh archive. [Capture fixture](../../evidence/P0-06-route-contrast/RouteContrastTests.swift) · [Measurement code](../../evidence/P0-06-route-contrast/MeasureRouteContrast.swift)
