# P0-06 native study execution

Work package P0-06. LEAD owns the local build and native compatibility corrections. The two independent roles are system_audit for code review and phase_audit for test execution. The target is the isolated synthetic NavigationStudy app on iOS Simulator.

Record the Xcode build, SDK/runtime, device and commands. Preserve baseline failures and rerun changed paths. Verify that the test enters the intended Meds link, reaches real confirmation-sheet controls and checks the original postconditions for draft retention, identity reset and End. Put evidence under `evidence/P0-06-native-execution/`.

The study uses synthetic input and its existing UI receipt. It has no product records, deployed backend, clinical guidance or signing changes. A current simulator run leaves minimum-OS, hardware, VoiceOver, participant and navigation-source findings outside its evidence. Changes to the UI do not refresh the frozen host mutation result. Whole-phase mutation evidence remains a separate gate.
