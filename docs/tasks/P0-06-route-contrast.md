# P0-06 contrast on the native study routes

Measure native Release captures on iPhone 17e with standard text in
system Light and Dark, with standard and increased contrast. Also
measure the Light configuration with Increase Contrast, Bold Text
and Differentiate Without Color enabled. Verify actual system settings
and the app's effective text accessibility traits. Restore any guest
Settings switches changed by the combined case.
[Study protocol](../reviews/P0-06-prototype-protocol.md)

The samples cover the End label and outcome, Food action, visible draft label
and controls, History explanation and return-to-End action, selected
and unselected native tab labels, and the text that separates unavailable
data from an explicitly recorded zero. The Add symbol is assessed as
an icon-only control. With and without the
color differentiation setting, the two Data Status states must still
explain the difference in words.

Convert exported PNGs to 8-bit sRGB. The pixel region is derived from
the corresponding native element frame after confirming the screenshot
scale. Inset button regions to exclude their edges. Count repeated
opaque pixels whose four neighboring pixels match. The resulting
text background must dominate the region and the glyph must have a distinct
repeated solid color. The Add control and the native tab bar have a
variable glass fill. Sample the center of Add's plus symbol and four
adjacent patches. Sample the tab label below the symbol, with bands
above and below the text as the adjacent fill. The small native tab label
requires at least four matching opaque interior pixels. Use the lowest
local contrast against the sampled fill colors. Review the reported locations in the source images
to confirm they belong to the intended glyph and adjacent fill. The
replay rejects missing or ambiguous samples. Compare the unrounded
ratio to 4.5:1 for normal text and 3:1 for the Add symbol.
[W3C text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [W3C non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

The first normal Light capture measured white End text on `#FF383C`
at 3.57:1 and the four blue action labels on `#E9E9EB` at 2.90:1.
The app now uses a tested darker End tint and applies its existing
adaptive primary tint to bordered action groups and tabs. The editable
draft has a permanent visible label with the same accessible field
name. The original and
scratch-adjusted samples are retained for comparison.
[Initial measurements](../../evidence/P0-06-route-contrast/initial-light-measurements.json)

The palette change modifies an application source in the P0 native
mutation inventory. The campaign on the earlier app revision becomes
historical. Run and verify a complete fresh campaign on the reviewed
source before closing P0.

Run the [replay](../../evidence/P0-06-route-contrast/replay.sh) from the
repository root with a private output directory, exact revision,
`light` or `dark`, and `normal`, `increased` or `combined`. The script
creates and disposes of its owned simulator, retains actual screenshots,
geometry and effective settings, and exits nonzero for a failed UI check
or an out-of-range contrast sample. Test instrumentation is appended in
a fresh archive. [Capture fixture](../../evidence/P0-06-route-contrast/RouteContrastTests.swift) · [Measurement code](../../evidence/P0-06-route-contrast/MeasureRouteContrast.swift)
