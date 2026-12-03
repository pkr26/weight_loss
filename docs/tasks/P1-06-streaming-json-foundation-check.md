# P1-06 streaming JSON foundation check

`P1-06-streaming-json-foundation-check` starts at `5597763` under D046. The
lead fixes the offline check. Separate code review and testing use the same
final revision. This component has no standalone product requirement IDs.

Run the verified `read_json_body_test.ts` cases through the ordinary foundation
entrypoint. Preserve the raw JSON, JWT and session test files and the existing
offline sandbox, lock, fixture permissions and failure ordering. Prove the new
suite is reached from the real command on the pinned toolchain and that the
guard rejects omission of the file from the selected command.
[Streaming JSON handoff](../handoffs/P1-04-streaming-json-ingress.md)
· [Foundation prerequisites](../../scripts/README-foundation.md)

Owned paths are the entrypoint, its selection test and command reference, this
brief and handoff, evidence, and the coordinated status and backlog map. Use the
retained JOSE archive to seed a scratch cache and the installed Xcode through a
process-local selection. No production environment, data migration or network
change is needed. Full CI and backend integration stay with the parent package.
