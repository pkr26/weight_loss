# P0-06 conditional Meds removal

LEAD adds native coverage for the D039 app layout and the dirty Meds removal
branches in P0-NAV-10. A separate reviewer and tester check the same snapshot.
Run Save, Discard and Cancel on Simulator with synthetic text.

The initial visible order is Today, Explore and Me. Enabling adds Meds last.
Save and Discard remove the tab and return to Today. Re-enabling restores the
correct session-only draft, either newly saved text or the prior saved value.
Cancel retains the mode and focus. No storage migration, health record, clinical
behavior or production navigation is changed by this study task.
