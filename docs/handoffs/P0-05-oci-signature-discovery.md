# P0-05 public OCI publisher artifact discovery

Independent code review and testing were green on exact revision
`e270aa58b013434c23efad085be612ed7e5d9b10`. The reviewer passed 29
offline controls. The tester passed 55 HTTP controls and rejected both
changed lock files before sending a request. They verified the same
archived observation and code digests.
[Independent review](../../evidence/P0-05-oci-signature-discovery/independent-review.json)
· [Independent test](../../evidence/P0-05-oci-signature-discovery/independent-test.json)

The December 1 public registry reads matched the bytes of both pinned
indexes and both Linux ARM64 manifests. Both index referrer lists were
empty. Each platform manifest had its pinned BuildKit provenance
attachment. All four legacy signature tags returned `MANIFEST_UNKNOWN`
after bounded retries. The recorded PostgreSQL index tag and Edge Runtime
index referrer requests initially returned rate limits. Publisher identity,
signatures held in other locations, and complete license attribution
remain open. [Observation and replay](../../evidence/P0-05-oci-signature-discovery/README.md)

The earlier reviews found errors in descriptor and response validation,
token handling across repository requests, and HTTP message framing. The
final code rejects malformed responses and removes echoes of all accepted
tokens from the combined result. The revised framing guards accept valid
HTTP/1.1 chunked bodies and supported fixed-length responses.
[Initial review](../../evidence/P0-05-oci-signature-discovery/initial-review.json)
· [Initial test](../../evidence/P0-05-oci-signature-discovery/initial-test.json)
· [Second review](../../evidence/P0-05-oci-signature-discovery/second-review.json)
· [Second test](../../evidence/P0-05-oci-signature-discovery/second-test.json)
· [Third review](../../evidence/P0-05-oci-signature-discovery/third-review.json)
· [Third test](../../evidence/P0-05-oci-signature-discovery/third-test.json)
