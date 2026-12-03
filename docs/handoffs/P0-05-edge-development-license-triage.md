# P0-05 Edge development image license triage

The pinned Linux ARM64 image's declared dynamic ELF dependencies join to eight
installed files and three Debian owners. The AArch64 interpreter is one of
those eight files. The three bundled ONNX paths match the same ARM64 library
in the locked upstream package. Its MIT notice and third-party notice digests
also match the lock. [Triage receipt](../../evidence/P0-05-edge-development-license-triage/triage.json)

| Debian owner | Linked files | Recorded notice |
| --- | ---: | --- |
| `libc6` | 6 | The glibc notice describes LGPL 2.1 or later for most library code and GPL 2 or later for associated utilities. |
| `libgcc-s1` | 1 | The shared GCC notice describes GPL 3 or later and a runtime exception for qualifying files. |
| `libstdc++6` | 1 | Its Debian copyright path resolves to the same `gcc-12-base` notice at the exact source version. |

All three original SPDX declarations remain `NOASSERTION`. The receipt records
the exact file ownership, notice bytes by digest and qualified wording. The
earlier synthetic smoke used the Edge image on an isolated network. The
current Postgres bootstrap keeps Edge disabled. BACKEND owns pin changes and
SECURITY owns renewed license review. A proposed distribution needs a separate
review against the exact image, recipients and applicable notice and source
obligations. [Notices](../handoffs/P0-05-edge-debian-notices.md)
· [Synthetic image compatibility](P0-05-supabase-image-compatibility.md)

The implementation check joined the three independently reviewed input packets
and rejected a mismatched image archive, package version, missing dependency,
Debian notice digest and ONNX notice digest. The check used retained evidence
on a Mac without the reference Docker environment. Static linkage, runtime-loaded
dependencies, other installed files and Postgres triage remain open under SEC-033.
There is no schema, migration or deployment change.

Separate code review and testing were green on `b09724b`. The tester also
verified the locked library and notice digests from a fresh official NuGet
archive and rejected six altered inputs.
[Code review](../../evidence/P0-05-edge-development-license-triage/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-development-license-triage/independent-test.json)
