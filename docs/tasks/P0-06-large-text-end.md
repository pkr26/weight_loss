# P0-06 largest text simulator check

LEAD owns the smallest study-only change needed to keep the Today End control
visible and tappable at the largest Dynamic Type size. A separate agent reviews
the code and another tests the exact same snapshot. Scope is P0-NAV-12's
largest-text, first-view End path on the current iPhone simulator.

Prove the larger launch configuration really increases the End control's size.
Require its full frame above the tab bar before scrolling, and verify real
activation reaches the synthetic End result. Preserve earlier default-size
behavior. Other appearance, locale, minimum OS, and participant cases remain
separate. D037 defers on-device VoiceOver to P10-03.
