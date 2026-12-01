# P0-05 Supabase image compatibility

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`885644ff6ca4ed263c4dd8d16a8ff96965dabded`. The exact Supabase CLI binary
reports 2.118.0 and embeds Edge image tag v1.76.2. Verified public OCI index,
Linux arm64 manifest and config bytes bind both pinned image references.
The exact upstream source license files matched their pinned Git blobs.
The registry omitted the digest header on the probe, so the byte digest
and index descriptors supplied the binding.
[Image lock](../../config/toolchain.P0-supabase-images.json)
[Registry check](../../evidence/P0-05-supabase-image-compatibility/registry-summary.json)

Each private engine pulled both exact index digests. PostgreSQL reported
17.6. The Edge image's executable printed `edge-runtime 0.1.0` and Deno
2.1.4. Docker recorded local image IDs and repository digests separately
from the registry config digest. The exact synthetic main service returned
HTTP 200 and the 23-byte fixed body on its own loopback. Network mode was
`none`, with no published ports, mounts or additional capabilities. Both
guest runs stopped with zero remaining containers or volumes. The
independent test also verified unowned host configuration stayed unchanged.
[Independent results](../../evidence/P0-05-supabase-image-compatibility/independent-test.json)

This records local development image compatibility and primary source
licenses. Bundled package licenses and hosted CI still need their own
evidence. P1 continues to own product database and service integration.
