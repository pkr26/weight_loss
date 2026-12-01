# P0-05 Supabase image compatibility

The lead owns this toolchain component. The baseline is `e710947`. A
separate independent code reviewer and tester verify the same final revision.
Use the [image lock](../../config/toolchain.P0-supabase-images.json) and the
verified [task-local container engine](../handoffs/P0-05-reference-container-engine.md).

Check that the pinned Supabase CLI embeds the declared Edge version and that
the PostgreSQL pin agrees with the earlier bounded local database evidence.
Resolve both public tags to their locked OCI indexes, select exactly one Linux
arm64 manifest each and verify the config digests. Verify both source license
blobs against their exact commits. Record registry and Docker-local identifiers
separately.

Pull only the pinned digests into the private task engine. Confirm that the
actual PostgreSQL and Edge executables report their expected versions. Start
the Edge runtime with an owned synthetic main service that returns a fixed
response. Check HTTP loopback inside the container with its network mode set
to `none`. Use no publish options, host directories, credentials or external
application traffic. Confirm container cleanup and stop the owned guest.

The Edge image release tag and the executable's Cargo version are separate
observations. Verify the actual version output in the lock and bind the
release tag to the registry index bytes.

Check raw version, digest, HTTP, network and cleanup receipts. The work
qualifies the two development image executables and Edge entrypoint. Bundled
licenses still need a package-level review. The production service and
P1 database migrations, contracts, authorization and seed remain separate.

## Synthetic service fixture

Place this input in a task-owned `index.ts` and copy its directory into the
task container. Start the locked image with `start --main-service /p0-main`.
Request `/` from the container's own loopback on port 9000, then verify
HTTP 200 and the body before removing the container.

```ts
Deno.serve(() => new Response("weight-loss-p0-edge-v1\n", {
  status: 200,
  headers: { "content-type": "text/plain; charset=utf-8" },
}));
```
