# Task Handoff: P0-05 Xcode acquisition route

- Task/work package: P0-05-xcode-acquisition / P0-05.
- Owner: `/root/xcode_acquisition`; integration/review owner: `/root`.
- Result: investigation complete; no native acquisition, compatibility, build or
  phase acceptance. No product requirement is verified.

Minimal probes reproduce the selected CLT/native-build failure, no Spotlight Xcode
bundle match and no MAS executable in PATH. These observations do not establish
exhaustive disk absence, a signed-out account or lack of administrator membership.
The parent separately observed that its noninteractive sudo readiness probe needs
a password. Exact outputs/hashes are in
`evidence/P0-05-xcode-acquisition/route-assessment.json` and linked packets.

[Apple](https://developer.apple.com/xcode/resources/) offers Xcode free through
the App Store and requires Apple Account sign-in for older developer downloads;
paid developer membership is unnecessary. Public Apple metadata currently reports
27.2, not the historical27.1 candidate, and does not establish an exact build or
locally available entitlement. No version is newly selected by this task.

Inspected [MAS7.0.0 source](https://github.com/mas-cli/mas/tree/7c70ffdfd9f71a654300a78b3b627782e6abe1b4)
and its [pinned documentation](https://raw.githubusercontent.com/mas-cli/mas/v7.0.0/README.md).
Install/get need root privileges and an App Store account. The declared commands
and option groups offer neither a separate download-only command nor an exact app
version selector. The accurate-outdated mode starts downloads and may show
dialogs, so it is unsuitable as a passive account check. Account/entitlement and
terms state remain unknown; no MAS binary was needed or installed to establish
these interface requirements.

No credential, cookie, Keychain/browser account state, sign-in, get/install,
privileged child action, archive download, terms acceptance or global application/
developer-directory change occurred. MAS is an investigated MIT-licensed upstream
tool, not a newly adopted product dependency. No schema/migration is implicated.

The packet records unexecuted MAS command shapes and all prerequisites, not an
approved unattended install. Root can use a concrete existing compatible Xcode
path or an authorized official archive supplied through a user-operated route,
then verify build/signature/SDK/runtime/terms and execute the native study.
Current host mutation checks proceed separately; P0 and P1–P8 are not advanced.
