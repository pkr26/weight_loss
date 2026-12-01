# P0-06 conditional Meds removal

Three native tests passed with separate code review and testing on iPhone 17e
Simulator. The app matches its approved provisional order, with Meds last
when enabled. Save and Discard remove Meds and return to Today. Re-enabling
restores the session-only value, with Discard dropping only the later unsaved
edit. Cancel keeps Meds enabled and restores typing in the existing draft.
[Independent Simulator evidence](../../evidence/P0-06-meds-removal/independent-final.txt)

The study uses synthetic state. No health records or other product
implementations were added. Exact Zero ordering will be checked later under
D039. Physical VoiceOver remains deferred to P10-03.
