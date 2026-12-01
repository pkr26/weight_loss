# Edge V8 source notice evidence

The archive retains nine unmodified source notices across six pinned
repositories. The verifier pins the source manifest digest before using its
provider records and prior code report digests. It checks notice bytes
against Git tree entries and checks the selected `.gitmodules` URLs and
submodule commit IDs against the Rusty V8 tree. It reconstructs 29 Git trees.
The verification report references positive code evidence for each family
from the same locked Edge executable. The original provider JSON responses
are embedded as strings in the compressed record, including Gitiles' XSSI
prefixes.
[Source and notice manifest](sources.json) · [Provider records](provider-records.json.gz)
· [Verifier](verify-notices.py) · [Verification report](verification.json)

| Source | Preserved notices |
| --- | --- |
| Rusty V8 wrapper | MIT notice |
| V8 engine | V8 root and earlier BSD notices, SunSoft fdlibm preservation notice, and Sun Strongtalk notice |
| ICU | Unicode License V3 and additional software and data terms included in the pinned `LICENSE` file |
| libc++ and libc++abi | Apache 2.0 with LLVM exceptions, legacy and additional terms in each exact `LICENSE.TXT` |
| Abseil | Apache 2.0 notice |

[Rusty V8 notice](https://github.com/supabase/rusty_v8/blob/57d783ad71294f2677394e2aaf2db1ae162c16d0/LICENSE)
· [V8 source notices](https://github.com/nyannyacha/v8/tree/44f1318d97f3588f3e5900b4896765cb51d4d757)
· [ICU notice](https://chromium.googlesource.com/chromium/deps/icu.git/+/9408c6fd4a39e6fef0e1c4077602e1c83b15f3fb/LICENSE)
· [libc++ notice](https://chromium.googlesource.com/external/github.com/llvm/llvm-project/libcxx.git/+/50ab693ecb611942ce4440d8c9ed707ee65ed5e8/LICENSE.TXT)
· [libc++abi notice](https://chromium.googlesource.com/external/github.com/llvm/llvm-project/libcxxabi.git/+/29b2e9a0f48688da116692cb04758393053d269c/LICENSE.TXT)
· [Abseil notice](https://chromium.googlesource.com/chromium/src/third_party/abseil-cpp.git/+/1f7e21e34c3807a8841c9562cfc8b3213eb50bfc/LICENSE)

The V8 code matches establish family-level correspondence. They leave the
linked inclusion of fdlibm, Strongtalk, ICU data, compiler runtimes and
other nested dependencies open. The archived notices establish pinned
source text. Image-delivered notice files, complete corresponding source,
and image and asset publisher signatures remain open.
[Rust source witnesses](../P0-05-edge-rust-linkage/README.md)
· [Native V8 correspondence](../P0-05-edge-v8-archive/README.md)

## Replay

Run from the repository root with Python 3.9 or newer. The verifier reads
the tracked files and prints the report. Exact notice bytes are available
in `notices/<source>/<original filename>.gz` under this directory.

```sh
(
  set -eu
  edge_notice_dir=evidence/P0-05-edge-v8-notices
  edge_replay=$(mktemp -d) || exit
  python3 -I -B -S "$edge_notice_dir/verify-notices.py" > "$edge_replay/verification.json"
  cmp "$edge_notice_dir/verification.json" "$edge_replay/verification.json"
)
```
