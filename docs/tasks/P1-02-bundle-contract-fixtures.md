# P1-02 bundle contract fixtures for iOS tests

Fix the independently observed full iOS ProductCore test failure: FastEnd
contract tests currently locate repository files through host #filePath, which
is not available inside an iOS simulator. Bundle the three canonical synthetic
fast.end fixture files into the test target and make both simulator and host
tests consume them. Preserve Contracts/v1/fixtures as source of truth and add a
deterministic parity guard to the offline foundation check so stale bundle
copies cannot silently pass. Do not modify production wire/validator behavior.

Test the full ProductCore package on iOS simulator and host, fixture parity
failure after a disposable mutation, and the complete offline check. Independent
source review then separate test are required. No product or phase gate claim.
