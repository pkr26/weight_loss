# P0-05 native layout remediation

Independent code review and independent testing are green on
`d5a43e73b326b73ee942e81e2d847546718664ad`. The six exact Debug
stock tests passed on iPhone SE (3rd generation) and iPhone 17e
simulators running iOS 27.2 build `24B8117`. The iPhone SE Release
check also passed. The compact 317 × 201.5 point End button fit
its 375 × 279 point viewport at the largest text size with a doubled
label. The Today outcome was reachable after tapping End. The full
synthetic-study accessibility disclosure was present. All owned test
simulators were removed.
[Independent review](../../evidence/P0-05-native-layout-remediation/independent-review.json) · [Independent testing](../../evidence/P0-05-native-layout-remediation/independent-test.json) · [Release result](../../evidence/P0-05-native-layout-remediation/lead-release-se-summary.json)

The older build clipped the first and last lines of End. The vertical
sizing variant at that revision ellipsized its label. Both still reported
the full accessibility text. The first banner adjustment made the
button tall enough but left the outcome unreachable. The final layout
uses a short synthetic banner when needed and places the Today outcome
directly after End. A fixed native corner radius keeps the red fill behind
all of the text. Independent raster checks measured `6.07:1` on each line
with zero exterior-white overlap. All 38 standard Light and Dark Release
contrast samples passed on the final revision.
[Original clipping](../../evidence/P0-05-native-layout-remediation/previous-se-sizing-comparison.json) · [Intermediate outcome failure](../../evidence/P0-05-native-layout-remediation/initial-banner-failure.json) · [Intermediate capsule failure](../../evidence/P0-05-native-layout-remediation/previous-capsule-visual-red.json) · [Final raster checks](../../evidence/P0-05-native-layout-remediation/independent-raster-backing.json) · [Light](../../evidence/P0-05-native-layout-remediation/rounded-contrast-light.json) · [Dark](../../evidence/P0-05-native-layout-remediation/rounded-contrast-dark.json)

The pinned targeted plan discovered 67 points. `mut_31d74f5381a3bb54`
failed the intended native Today title assertion in Light and Dark.
`mut_3038ff33a9a96456` survived all three focused tests. Its cropped
multiline button was byte-identical to stock in this repaired layout.
Retain that point in the complete fresh campaign. The full campaign,
remaining focus checks and P10-03 physical verification are pending.
[Runbook](../tasks/P0-05-native-layout-remediation.md) · [Title result](../../evidence/P0-05-native-layout-remediation/independent-title-se-summary.json) · [Vertical sizing result](../../evidence/P0-05-native-layout-remediation/independent-vertical-se-summary.json) · [Physical ledger](../deferred-device-verification.md)
