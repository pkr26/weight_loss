# P1-02 bundle contract fixtures

The ProductCore test target bundles three synthetic fast.end fixtures and
loads them without relying on a host filesystem path. The offline check compares
their exact bytes against the canonical Contracts/v1 fixtures before tests.
Independent [review](../../evidence/P1-02-bundle-contract-fixtures/independent-review.md)
and [testing](../../evidence/P1-02-bundle-contract-fixtures/independent-test.md)
passed, including full host and iOS simulator suites and deliberately altered
fixtures. The earlier full-iOS failure is retained in timer test evidence.
