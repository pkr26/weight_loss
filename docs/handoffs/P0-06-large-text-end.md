# P0-06 largest-text End handoff

The default layout hid the End control at the largest Dynamic Type size.
The study now pins the same End button at accessibility sizes and retains
standard-size scrolling. An intermediate unconditional pin occluded a picker
in the standard layout. The final split fixes that observed regression.

Independent code review passed. Independent tests passed for the effective
largest Dynamic Type category and full unscrolled End frame, the original
standard-size End, and the standard-size future-day adaptation flow on iPhone
17e Simulator. The earlier full 12-case run belongs to the previous revision.
Appearance, locale, minimum OS and the rest of P0-NAV-12 remain separate. VoiceOver
remains deferred to P10-03 under D037. [Independent result](../../evidence/P0-06-large-text-end/independent-review.json)
