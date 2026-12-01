# P0-06 simulator silent presentation

Run the same visible Today End, Food draft correction, History, and
return-to-End steps with stock sound and with zero simulator audio
output and Reduce Motion enabled. Verify the labels, synthetic End
notice, preserved draft, and explicit unavailable History details.
Keep the route screenshots and record the effective UIKit and SwiftUI
Reduce Motion flags from the app process. The probe records locale,
time zone, the guest audio-session volume, and the haptic capability.
[Study protocol](../reviews/P0-06-prototype-protocol.md)

The Xcode audio setting addresses the owned simulator UUID. Read its
current positive volume before changing it. Confirm zero immediately
before and after the muted UI replay and restore the original value
before disposing of the simulator. The `AVAudioSession` observation is
available as a separate guest audio reading. In the muted run restore
and read back the actual Reduce Motion switch in Settings.
[Apple simulator audio controls](https://developer.apple.com/documentation/xcode/configuring-the-environment-of-a-simulated-device)

The Settings exploration on iPhone 17e, iOS 27.2 did not expose the
expected Sounds & Haptics or Accessibility Touch controls in their
navigation attempts. The app observer verifies the simulator haptic
capability directly without running a haptic engine. P10-03 retains
actual vibration and physical Silent Mode behavior. Alternative-input
coverage remains tracked in the keyboard and assistive-device evidence.
[Apple haptic simulator limits](https://developer.apple.com/documentation/corehaptics/playing-a-custom-haptic-pattern-from-a-file)

Run the [replay script](../../evidence/P0-06-silent-presentation/replay.sh)
from the repository root with an existing private output directory,
candidate Git revision, and `stock` or `muted`. Use an independent
owned simulator for each invocation. The runner archives the exact
Release source and appends the test and observer in scratch. The
checked-in prototype source stays the baseline for app functionality.
[UI test](../../evidence/P0-06-silent-presentation/SilentPresentationTests.swift) ·
[App observer](../../evidence/P0-06-silent-presentation/SilentPresentationProbe.swift)
