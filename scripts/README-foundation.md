# Offline foundation checks

From the repository root on macOS arm64, run `make foundation-check` or
`/usr/bin/python3 -I -B scripts/check_foundation.py`. The command validates the
planning structure and synthetic contract fixtures, runs their negative tests
and the entrypoint guard tests, verifies that the five bundled FastEnd test
resources exactly match the canonical contract fixture bytes,
tests the ProductCore, ProductDesign and ProductData Swift packages, and runs the backend
raw JSON, streaming JSON body, JWT identity, session policy, and request
authentication Deno tests. The Python command exits
1 for a failed check and 2 for a missing or mismatched prerequisite; `make`
reports a nonzero status for either failure. It stops at the first failed
group. No network, signing or real credentials are needed.

Xcode 27.2 build 27B52 and its Swift 6.4.2 are required. The selected Xcode is
read from `xcode-select`; pass `--developer-dir` to the Python command to select
an explicit `Contents/Developer` directory without changing system settings.
The pinned Deno 2.9.8 binary and its SHA-256 come from
`config/prototype-tools.lock.json`. Use `--deno` for another copy of the same
verified binary. The default Deno dependency cache is
`~/Library/Caches/weight-loss-dev-tools/foundation-deno-cache`; use
`--deno-cache` for an existing populated cache. The frozen `backend/deno.lock`
pins the JOSE dependency. The entrypoint never downloads a missing dependency:
the cache must be populated separately from trusted sources with the frozen lock.
For a fresh cache, this one-time preparation downloads the exact pinned npm
artifact from the official registry and may use network access:

```sh
mkdir -p "$HOME/Library/Caches/weight-loss-dev-tools/foundation-deno-cache"
env -i PATH=/usr/bin:/bin HOME=/var/empty DENO_NO_UPDATE_CHECK=1 \
  DENO_DIR="$HOME/Library/Caches/weight-loss-dev-tools/foundation-deno-cache" \
  "$HOME/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno" \
  cache --frozen --config backend/deno.json \
  backend/supabase/functions/_shared/verify_identity_test.ts
```

The runner verifies the copied package's canonical 80-file tree digest. The
pin was calculated from the official npm archive after its SHA-512 matched the
frozen lock. This checks exact package bytes, not the package's safety.

The process uses a temporary HOME and build directories and supplies an explicit
environment. It copies only the pinned JOSE package into a temporary Deno cache;
the supplied cache is not modified. All child tools and their descendants run
under the macOS `sandbox-exec` profile that denies network access. Python and
Deno checks are also denied writes outside the task's temporary directory. Deno also
runs with `--cached-only`, a frozen lock, and read permission only for the
synthetic fast-end fixture. On the tested Deno 2.9.8, `--cached-only` alone can
still attempt to download an uncached npm package; the OS sandbox enforces the
network denial. ProductCore and ProductDesign must have no package dependencies;
ProductData may depend only on the canonical local ProductCore package, whose
own manifest is checked. Automatic resolution and prefetch are disabled.
SwiftPM's own nested sandbox is disabled because macOS rejects applying it
inside the outer sandbox. Swift's build engine cannot run with the additional
write restriction on the tested Xcode version; its HOME, build, configuration,
security and cache paths are redirected to temporary storage, but filesystem
writes are not OS-confined. All profiles permit filesystem reads, so run checks
only on trusted repository source.
ProductData's synthetic fixture roots are created in a separate uniquely owned
directory under the OS-reported per-user temporary directory, as required by the
fixture APIs. The runner waits for test processes to exit before cleaning its
owned directories; no preexisting user fixture directory is used or removed.
An interrupted or killed runner may leave its uniquely named temporary files.
This cleanup is not a defense against a malicious process running as the same user.
This component does not establish complete CI, clean-checkout dependency
bootstrap, iOS UI or physical-device behavior, Postgres integration, backend
authorization, mutation coverage, clinical readiness, or a phase gate.
