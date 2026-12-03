# P1-05 guest privacy availability

`P1-05-guest-privacy-availability` starts at `7042aff` with `/root` as IOS
owner. Separate code review and simulator testing apply to one exact revision.
This work contributes to the native steps of `enh.local_guest` and
`enh.privacy_center` and uses the accepted guest, optional account and purpose
consent contracts under D046.

Open a read-only Account & privacy screen from Settings. Show the guest
state and distinct availability for cloud sync, cloud AI, cloud photo
processing and private sharing. Explain account and purpose permissions,
including the separate photo permission. Current cloud features remain
unavailable in this shell. There are no granted consent receipts or new
authentication, network, permission or persistence paths.

Owned paths are the Settings route in `AppShellView.swift`,
`GuestPrivacyView.swift`, the generated app project, the related UI tests,
this task and its handoff and evidence, plus the status and backlog map.
Regenerate from the existing spec and verify the guest and unavailable states,
return to Settings and preserved Me tab on an owned simulator. Preserve the
existing unavailable Meds regression. Actual authorization and durable consent
remain with the owning phases. There is no migration.
[Product screens](../product-and-design.md)
· [Consent contract](../data-and-sync.md)
