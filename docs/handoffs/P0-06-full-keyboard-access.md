# P0-06 simulator keyboard diagnostics

Independent code review and testing cover `94651c85cd3a463bf15fe379859c350c56a3e161`.
The Release navigation tree is
`527244ca9970d15d1054af408635c164962624bf`. The replays used owned
compact iPhone 13 mini simulators running iOS 27.2 build `24B8117`.

The stock Full Keyboard Access switch read off, then on, and the final
restoration read off. A first independent attempt on superseded
`98f243be856b60cb0090a504bbbdda16a4407ba3` caught a missed restoration
tap despite being on the correct Settings page. The final runner retries
against the actual value, resumes from both intermediate Settings pages,
and attempts simulator cleanup independently of socket cleanup. The
working revision tests both intermediate pages and retains the durable
result artifacts. The separate root replay reproduced the positive
control, and the altered script and foreign vendor controls were
rejected before a simulator was created.

The three navigation diagnostics preserve the observed failures under
XCTest and direct DTUHID. The positive control delivered the literal `a`
and `b` into a touch-focused synthetic text field. In Settings, an
initial system focus highlight disappeared with Tab. Subsequent
Shift-Tab, Tab-H and Escape did not move the highlight or open help.
The keyboard-only study path did not reach End. The independent green
verdicts cover the diagnostic and verified restoration. Simulator Full
Keyboard Access traversal, End activation and physical pairing remain
pending. The simulator route needs the named simulator selected in Device
Hub with simulated hardware keyboard enabled and observable stock focus
movement before replaying the study route. Physical input remains at
P10-03. [Keyboard runbook](../tasks/P0-06-full-keyboard-access.md)

On December 1 at 22:26 MST, a fresh host check confirmed that the command
process lacked accessibility control and event posting access. The
check found no Simulator or Device Hub GUI process and no documented
keyboard input operation in `simctl io`. Simulator traversal and End
activation remain unverified.
[Read-only host preflight](../../evidence/P0-06-full-keyboard-access/host-preflight-2026-12-01.json) ·
[Host preflight review](../../evidence/P0-06-full-keyboard-access/host-preflight-independent-review.json) ·
[Independent host replay](../../evidence/P0-06-full-keyboard-access/host-preflight-independent-test.json)

All four independent probes produced the stock, enabled and restored
switch attachments and released their owned simulators. The three
negative probes returned the expected XCTest failures. The first also
rethrew the same test error after restoration. The direct replay
preserved the labelled A/B chooser while its status clock advanced.
The printable control passed with zero failures or skips.
[Independent review](../../evidence/P0-06-full-keyboard-access/independent-review.json) ·
[Independent testing](../../evidence/P0-06-full-keyboard-access/independent-test.json) ·
[Stock screen comparison](../../evidence/P0-06-full-keyboard-access/hid-stock-screens.json) ·
[Superseded result](../../evidence/P0-06-full-keyboard-access/superseded-independent-summary.json)
