# P3-02 running timer view

Implement an original native SwiftUI running-timer presentation as a standalone
ProductFeatures component, using reviewed DesignSystem styles and explicit
presentation inputs/callbacks. Support elapsed and remaining display when
provided, a neutral target-reached state that never ends a fast, and a
review-needed clock state. Keep an accessible End fast action reachable even
when time needs review or the target is not reached; do not require a reason,
penalize early stopping, invent a target or make physiological/clinical claims.
Use scalable semantic typography, localized labels and clearly announced
duration units; support light/dark, large text and reduced motion.

Use synthetic previews/test fixtures only. Do not wire to app navigation,
automatically start/end/save a fast, grant eligibility, fabricate persistence
or claim a completed product feature. Duration values must derive from provided
validated projections, not an independent continuously running timer.

Independently review and test default/target reached/clock review, elapsed and
remaining, always-available End callback, actual light/dark/large-text rendering
and semantic accessibility. Physical VoiceOver, persistence and P2/P3 gates
remain open.
