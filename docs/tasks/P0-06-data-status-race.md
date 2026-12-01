# P0-06 data status test timing

The native mutation baseline exposed a repeated failure opening the Data Status
disclosure immediately after resetting the study. The captured accessibility
hierarchy shows the disclosure remained closed and the tap landed at its
previous position. Stabilize the test interaction with bounded failure behavior,
then independently review and test the revised test on the simulator.

The native mutation run must be restarted on the revised test snapshot. Keep
the earlier failed results and phase gate open.
