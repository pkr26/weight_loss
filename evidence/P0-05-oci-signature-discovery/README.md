# Public OCI publisher artifact discovery

The scanner reads the two pinned ECR Public repositories. It verifies
the exact index and Linux ARM64 manifest bytes before discovering
related artifacts. It records the observed response codes, digests
and descriptors for OCI referrers and legacy Cosign signature tags.
The known BuildKit attachments are checked against the platform
subject and pinned provenance layer.
[Locked image inventory](../../config/toolchain.P0-supabase-images.json)
· [Pinned BuildKit provenance](../../config/toolchain.P0-image-license-inventory.json)
· [Discovery task](../../docs/tasks/P0-05-oci-signature-discovery.md)

Run the following from the repository root. Save new observations
separately because registry responses can change.

```sh
oci_discovery=$(mktemp) || exit
python3 -I -B -S evidence/P0-05-oci-signature-discovery/discover.py > "$oci_discovery"
```

The anonymous token is held in memory. Authorization values,
token-response bodies and echoes of either repository token are omitted
from evidence. The verifier accepts UTF-8 JSON in responses with an exact
length or complete plain chunked framing. Other framing is inconclusive.
OCI descriptor media names must be syntactically valid. Unknown valid
media names remain visible in the result.
[HTTP framing](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3)
· [JSON encoding](https://www.rfc-editor.org/rfc/rfc8259.html#section-8.1)
· [OCI descriptor format](https://github.com/opencontainers/image-spec/blob/v1.1.1/descriptor.md)

Recorded availability applies to the checked registry locations and time.
Publisher identity and signature verification remain open.

The recorded run verified all four subject digests. Both index
referrer lists were empty. Each platform manifest listed its one
known BuildKit provenance attachment. The four legacy signature
tag probes ended with `MANIFEST_UNKNOWN`. The PostgreSQL index tag
first returned a rate limit, which is retained in the attempt list.
[Recorded observation](observations.json)
