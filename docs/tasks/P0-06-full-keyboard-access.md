# P0-06 simulator Full Keyboard Access

Exercise focus and End on an owned iPhone simulator. Read the stock off
value in Settings, then enable Full Keyboard Access. Use Tab and Space
to select provisional layout A and reach End without touching the study
interface. Verify Shift-Tab moves focus to a named control and Tab
returns to End. Use Space to activate the labelled End control. Observe
the result first appears after activation. Restore the system switch
and read it back. [Apple keyboard controls](https://support.apple.com/guide/iphone/control-iphone-with-an-external-keyboard-ipha4375873f/ios)

## Simulator diagnostics

The Release app baseline has navigation tree
`527244ca9970d15d1054af408635c164962624bf`. Earlier replays on iPhone 13
mini and iOS 27.2 enabled the Settings switch and produced these results.

| Probe | Observation |
| --- | --- |
| XCTest Tab | Visible layout A reported no focus after 24 Tab events. [XCTest result](../../evidence/P0-06-full-keyboard-access/first-injected-tab-failure.json) |
| XCTest Tab and Space | Eight pairs left the layout chooser in view. Settings read back off. [XCTest result](../../evidence/P0-06-full-keyboard-access/second-injected-tab-space-failure.json) |
| Direct DTUHID | The companion acknowledged all 16 Tab and Space requests. All 16 screenshots had the same SHA-256. The frontmost AX tree exposed both layout controls and six unfocused nodes. The activation assertion failed and Settings returned to the root before switch restoration could be read. The owned simulator was disposed of. [Result](../../evidence/P0-06-full-keyboard-access/direct-hid-activation-failure.json) · [AX snapshot](../../evidence/P0-06-full-keyboard-access/direct-hid-ax-snapshot.json) · [Layout image](../../evidence/P0-06-full-keyboard-access/direct-hid-layout-after-tab.png) |
| Stock Settings and printable input | The live Settings focus highlight was visible before Tab and absent afterward. Shift-Tab, Tab-H and Escape produced identical after images. The same DTUHID transport inserted the literal `a` then `b` into an explicitly touch-focused synthetic field, and Settings read back off. [Result](../../evidence/P0-06-full-keyboard-access/stock-and-printable-control.json) · [Before Tab](../../evidence/P0-06-full-keyboard-access/settings-before-tab.png) · [After Tab](../../evidence/P0-06-full-keyboard-access/settings-after-tab.png) · [Printable control](../../evidence/P0-06-full-keyboard-access/printable-control.png) |

The required focus traversal and activation therefore remain unverified.
Device Hub exposes **Device > Keyboard > Simulate Hardware Keyboard** for
the selected simulator. This host's command process has no accessibility
control grant, and the installed Device Hub supplies no scripting
interface to that menu item. A GUI session with keyboard input can
exercise the switch on the selected simulator. Start by observing stock
Settings focus move with Tab or command help open with Tab-H. Then run
the study route above. Physical pairing and traversal remain open at
P10-03.
[Apple Device Hub](https://developer.apple.com/documentation/xcode/interacting-with-your-app-in-device-hub)

Apple's accessibility testing guide requires an actual iPhone for Voice
Control and Switch Control. The selected physical variants are pending at
P10-03. The simulator Full Keyboard Access route still needs a Device Hub
session that delivers the stock keyboard focus commands above.
[Apple accessibility testing guide](https://developer.apple.com/documentation/accessibility/performing-accessibility-testing-for-your-app)
· [P10-03 physical check ledger](../deferred-device-verification.md)

## Replay

Run the [replay script](../../evidence/P0-06-full-keyboard-access/replay.sh)
from the repository root, with an existing private output directory and
the candidate Git revision. The script archives the native source and
supplemental files from that revision. It creates its own simulator and
emits a result bundle and summary after XCTest exits. Run one method per
invocation. The [XCTest probes](../../evidence/P0-06-full-keyboard-access/FullKeyboardAccessTests.swift)
require the three standard arguments. The
[direct HID probes](../../evidence/P0-06-full-keyboard-access/SimulatorHIDProbes.swift)
require a verified vendor directory as the fourth argument.

| Method | Expected on the current host |
| --- | --- |
| `testFullKeyboardAccessReachesAndActivatesEnd` | Failure on layout focus; the actual switch is restored. |
| `testKeyboardEventsCanOpenAStudyLayout` | Failure on layout activation; the actual switch is restored. |
| `testFullKeyboardAccessWithSimulatorHID` | Failure on layout activation; the actual switch is restored. |
| `testSimulatorHIDStockAndPrintableControls` | Pass for literal printable key delivery, navigation from both intermediate Settings pages, and switch readback. Independently compare the Settings images for Full Keyboard Access focus. |

Use official idb v1.8.0 release `6109eb239979a5ff2550f86502307d0afb5c6889`.
Verify archive SHA-256 before extracting. Extract the companion archive
under `companion/` in the vendor directory. Extract regular Python files
only from the CLI bottle's `idb-cli/1.8.0/libexec/lib/python3.14/site-packages`
into `site-packages/` under that same directory, preserving their relative
paths. Keep the generated protobuf module and the pure Python `google`
package. Reject absolute paths and parent traversal. The
[HID probe client](../../evidence/P0-06-full-keyboard-access/hid-probe-client.py)
uses the generated schema and host curl's HTTP/2 support over a private
Unix socket. The runner also verifies the installed companion and
generated schema, and records both digests in each HID replay.
[Official vendor release](https://github.com/meta/idb/releases/tag/v1.8.0)

| Release archive | SHA-256 |
| --- | --- |
| `idb-companion.macos-arm64.tar.gz` | `0c6712efea15926e163160bce2295c02a01dd26b2e488089536e2f18028c4c3a` |
| `idb-cli-1.8.0.arm64_tahoe.bottle.tar.gz` | `118a6f1e7c5e1a8f66ceeebcd2d958ff6c6a4de680d58f5a2303676391f68155` |
