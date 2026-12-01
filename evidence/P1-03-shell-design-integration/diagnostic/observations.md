# Pre-fix diagnostic observation

Tested 2026-11-29: AppShellView.swift SHA-256
`32ffcfd1b328a6b53d8685cd6a8e73c4f0822d47efecdf4f7d887aafa614e398`.
This is a diagnostic revision, not final acceptance.

The clean existing UI suite passed 4/4. Four separate scratch-only probes passed
under system light/dark appearance and large/accessibility-extra-extra-extra-large
content sizes; each covered Today, Explore, Me, Settings, optional Meds, and
selected-Meds removal. Their xcresult summaries, settings, screenshots and
geometry traces are retained in this directory. Simulator
FD0C1F04-0934-4F05-9400-2AD600EFC36C was deleted successfully.

Visual/pixel analysis of normal-size native Settings screenshots found the
light enabled switch thumb #FFFFFF against track #285B40 (7.893:1) and dark
thumb #FFFFFF against track #C6E2AB (1.412:1). The dark track against the
surrounding row #1C1C1E is 12.046:1. The low thumb/track distinction is a
review finding; it is not by itself a complete accessibility verdict.

On Me screenshots, dominant native Settings gear foreground/background and
selected tab foreground/background were light #25583C/#F8F9F3 (7.810:1),
light #1F5135/#E5E6DF (7.310:1), dark #E1FFC9/#2F3E37 (10.374:1), and dark
#D2F5BB/#14261E (13.214:1), respectively. These are sampled simulator pixels,
not guaranteed across devices, rendering materials or OS versions.
