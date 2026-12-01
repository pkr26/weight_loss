# P0-05 reference Mac container engine

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`9da0d1c2b9d3d9685aef1d8a223a23536638f76b`. Both verified the exact
Colima, Lima and Docker artifacts against their pins. The guest archive
matched both SHA-256 and SHA-512. The three primary license blobs matched
at their pinned source revisions.
[Toolchain lock](../../config/toolchain.P0-containers.json)
[Independent artifacts](../../evidence/P0-05-reference-container-engine/independent-artifacts.json)

A fresh Apple Silicon VZ guest ran Docker Engine 29.5.2 with the matching
host CLI, communicating through the named task Unix socket. The independent
engine had no images, containers or volumes and only the expected default
networks. Inspection covered 31 guest mount entries with no host share.
The task config allowed private Docker and containerd Unix socket forwarding
and Lima's local SSH transport. Automatic application TCP forwarding and
SSH-agent forwarding were disabled. The task Docker context stayed default.
Unowned Colima, Lima, Docker and host SSH config snapshots matched before and
after testing. Both task guests stopped successfully.
[Independent engine result](../../evidence/P0-05-reference-container-engine/independent-test.json)

Review corrected the wording around Colima's host SSH config switch and
required the staged executables before startup. The final verification used
the corrected commands. The developer engine is qualified on the reference
Mac. Supabase image compatibility, bundled licenses and hosted CI each need
their own results. The P0 gate remains open.
