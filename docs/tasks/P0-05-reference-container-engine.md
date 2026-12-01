# P0-05 reference Mac container engine

The lead owns the local container-tool compatibility component. Its baseline
is `e278c1c`. Independent code review and testing must use the same final
revision. Use the [container toolchain lock](../../config/toolchain.P0-containers.json)
and the archived P0 isolated-engine approach. Keep the Docker CLI at the exact
29.5.2 pin already recorded for the later database bootstrap.

Verify the macOS arm64 release archive digests and extracted executable hashes
before launching any tool. Check the guest archive's SHA-256 and SHA-512.
Start a fresh short-profile Colima VZ guest in private, task-owned Colima,
Lima and Docker configuration paths. Disable mounts, automatic host port
forwarding, SSH-agent forwarding, changes to host `~/.ssh/config`, template
loading and context activation. The guest still has task-local SSH configuration
and a loopback transport. Keep the host's existing Docker context and VM profiles.

Address the Docker engine using its exact task-owned Unix socket. Verify the
actual client and guest engine versions, guest architecture, default networks,
empty container and volume lists, and lack of host mounts. Stop the task guest
and record its final state. Keep receipts for any failed attempts. The scope
is local reference-Mac developer engine readiness. Supabase image compatibility,
bundled image licensing, hosted CI and all product backend work remain separate.

## Reproduce the engine probe

Create a fresh private task root with a short path under `/tmp`. Stage the
verified Lima archive and Docker CLI bottle into its `tools` directory and
add the verified Colima binary to `tools/bin`. Add a task-local `tools/bin/docker`
link to the pinned extracted binary. Store the verified guest archive as
`downloads/guest`. In a fresh shell scoped to that root, use a new `wlp0dev`
profile and unset ambient Docker context and host settings. The checks use
Lima's generated `colima-wlp0dev` instance in that private root.

```sh
# Run in a task shell after setting p0_vm to the fresh private root.
: "${p0_vm:?Set p0_vm to the fresh private task directory}"
test -d "$p0_vm" && test ! -e "$p0_vm/l/colima-wlp0dev" && test ! -e "$p0_vm/c/wlp0dev" || exit 1
test -x "$p0_vm/tools/bin/colima" && test -x "$p0_vm/tools/bin/limactl" && test -x "$p0_vm/tools/bin/docker" || exit 1
unset DOCKER_CONTEXT DOCKER_HOST COLIMA_PROFILE
export COLIMA_HOME="$p0_vm/c" LIMA_HOME="$p0_vm/l"
export DOCKER_CONFIG="$p0_vm/d" XDG_CONFIG_HOME="$p0_vm/x"
export PATH="$p0_vm/tools/bin:$PATH"
"$p0_vm/tools/bin/colima" start --profile wlp0dev --activate=false --template=false \
  --ssh-config=false --ssh-agent=false --mount none --port-forwarder none \
  --cpus 2 --memory 3 --disk 20 --root-disk 20 --vm-type vz --runtime docker \
  --binfmt=false --disk-image "$p0_vm/downloads/guest"
```

Check that the expected profile is running before selecting
`unix://$COLIMA_HOME/wlp0dev/docker.sock`. Use `docker --host` with that socket
for `version`, `container ls --all`, `volume ls` and `network ls`. Run
`limactl shell --workdir / colima-wlp0dev findmnt --json` and inspect all
children in the mount tree. Stop only this profile with
`colima stop --profile wlp0dev` and query the resulting Lima status. Record
engine access through the task Unix socket and separate the guest SSH transport
from any application port bindings.
