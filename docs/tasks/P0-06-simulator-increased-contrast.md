# P0-06 simulator Increase Contrast checks

Baseline `bd650af`. The lead owns the P0-NAV-12 simulator test slice.
Separate reviewers verify the same existing Release UI and tests.

Use an owned iPhone 17e simulator on the installed standard iOS 27.2
runtime. Enable system Increase Contrast and run the existing largest-text
End test in system Light and Dark. Retain the queried system settings
before and after each run, the native result and any rendered attachment.
Check full End placement, target size, label and activation.

This slice verifies the End interaction under the named simulator setting.
Quantitative contrast ratios, localization, other accessibility variants
and physical-device testing retain their separate evidence. The mutation
campaign's frozen app and test inputs stay available at their existing
revision.
