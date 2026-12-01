# P1-02 domain identifiers

The Foundation-only ProductCore package now contains distinct `RecordID`,
`WorkspaceID`, `DeviceID` and `CommandID` types. Their single-string Codable
representation follows the canonical lowercase UUIDv4 contract.

Independent review confirmed the contract. A separate tester ran the clean
Swift package tests, decoded real synthetic command fixtures, checked the
version and variant combinations, and confirmed that one identifier type
cannot be assigned to another. [Review](../../evidence/P1-02-domain-identifiers/independent-review.json) · [Test evidence](../../evidence/P1-02-domain-identifiers/independent-test.txt)

Units, clocks, policy versions, command contracts and platform integration
remain open under P1-02.
