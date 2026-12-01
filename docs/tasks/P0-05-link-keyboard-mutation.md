# P0-05 typed link and keyboard focus

Baseline `c425b4e`. The lead owns
`Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift`.
A separate reviewer and a separate tester assess the same frozen revision.

P0-NAV-07 and P0-NAV-08 cover the study keyboard and closed link allowlist.
Submit an unsupported route from the native keyboard while on Today.
The keyboard should dismiss, Today should stay selected, and the notice
should tell the user the link is unsupported.

Execute the clean test and apply the exact archived `mut_07e6f458ea858556`
patch in an isolated native build to check that the keyboard assertion detects
the focus inversion. Keep simulator proof separate from the P10 physical
assistive-input checks and the whole-phase mutation campaign.
