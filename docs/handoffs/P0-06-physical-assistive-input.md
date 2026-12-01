# P0-06 assistive input coverage

Independent documentation review and testing were green on exact
revision `189e94f57c53d000339d9fccf21728629bae6f9e`. The tester passed
16 scope controls, all 247 Python tests, 14 policy tests and 19 synthetic
contract fixtures. Both checked Apple's guidance and the selected host
capabilities.
[Independent review](../../evidence/P0-06-physical-assistive-input/independent-review.json)
· [Independent test](../../evidence/P0-06-physical-assistive-input/independent-test.json)

Applicable Voice Control and Switch Control walkthroughs are pending at
P10-03. Simulator Full Keyboard Access still needs stock system focus
movement and labelled End activation in P0-06. The host Swift probe
reported absent Accessibility trust for its own process. Reviewed
findings from six consenting adults remain pending in P0-06.
[Local capability record](../../evidence/P0-06-physical-assistive-input/availability.json)
· [Keyboard runbook](../tasks/P0-06-full-keyboard-access.md)
· [Physical ledger](../deferred-device-verification.md)
