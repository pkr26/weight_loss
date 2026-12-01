# P0-06 simulator locale presentation

Independent review and simulator testing cover
`740e1712b61ab2c71f8558fb77eb295129ad5592` on underlying navigation
source tree `527244ca9970d15d1054af408635c164962624bf`. The four app
launches ran the Release study on an owned iPhone 13 mini simulator,
iOS 27.2 build `24B8117`.

The same End, draft and History actions worked in stock US, metric
France-region, doubled string and RTL configurations. The full End
target stayed visible. The doubled label read `End sample fast End
sample fast` and the native tabs changed horizontal order only in the
RTL case. Draft text `synthetic draft 1,5` survived closing and reopening
before explicitly saving for the session. History retained its visible
unavailable-record and chart explanation and the return-and-End action.

The regional launches independently observed decimal point and comma,
US and metric conventions, Sunday and Monday first weekdays, and 12-
and 24-hour output from the same fixed epoch in the Phoenix display
zone. The active process time zone in the metric case was New York.
The real study retained the Nov 14–18 sample days and explicit Phoenix
zone in both regions. The test observer's time and decimal examples
exercise Foundation formatting. The prototype only has its existing
fixed study days and free-text input. [Locale runbook](../tasks/P0-06-locale-presentation.md)

The first replay exposed an XCTest limit when querying the complete
Study window with an identifier. The test now compares the full
accessibility label. The next independent replay exposed a race
between the disappearing editor and the Me tab after successfully
saving. The final revision waits for the editor to leave and the
original tab to become hittable. The earlier lead replay had succeeded
with a documented simulator idle delay. The independent failures and
the corresponding fixes are retained.

The independent replay passed one XCTest with four application
configurations, zero skips or failures, four process observations and
ten rendered screenshots. The End target was at least `145.33 × 58` pt
and the doubled label occupied `271 × 58` pt. Five altered observation
sets failed replay validation. The tester verified disposal of its
owned simulator.
[Paired verdicts](../../evidence/P0-06-locale-presentation/independent-review.json) ·
[Independent testing](../../evidence/P0-06-locale-presentation/independent-test.json) ·
[Long-query failure](../../evidence/P0-06-locale-presentation/first-window-query-failure.json) ·
[Expanded editor timing failure](../../evidence/P0-06-locale-presentation/expanded-dismissal-failure.json)
