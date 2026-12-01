# P0-05 public OCI publisher artifact discovery

Inspect the locked PostgreSQL and Edge Runtime index and Linux ARM64
manifest digests in their configured ECR Public repositories. Verify
all four original manifest byte digests and their platform or
configuration bindings. Use the public pull-token endpoint with no
account credentials. Keep the token out of all output and evidence.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [ECR Public access](https://docs.aws.amazon.com/AmazonECR/latest/public/public-registries.html)
· [ECR Public OCI 1.1 support](https://aws.amazon.com/about-aws/whats-new/2024/06/amazon-ecr-oci-image-distribution-version-1-1/)

Check OCI referrers, the OCI digest tag fallback when the API gives
404, and the legacy Cosign signature tags. Verify the two known
BuildKit attachments against their pinned bytes, exact subject and
SLSA layer. Report other descriptors as unresolved candidates. Keep
transport failures, rate limits, invalid responses or pagination
visible as inconclusive. No missing-artifact observation supplies
publisher authentication or covers a separate signature store.
[OCI Referrers API](https://github.com/opencontainers/distribution-spec/blob/v1.1.1/spec.md#listing-referrers)
· [Cosign legacy lookups](https://github.com/sigstore/cosign/blob/v2.5.0/pkg/oci/remote/remote.go#L98-L123)
· [Docker attestation manifests](https://docs.docker.com/build/metadata/attestations/attestation-storage/)

Obtain separate code review and testing on the same revision.
Exercise actual public reads and controls for verified and changed
digests, a positive signature candidate, HTTP errors, pagination,
fallback, malformed data and credential isolation.
