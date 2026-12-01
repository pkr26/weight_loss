# P1-02 local command metadata

Implement a small immutable Foundation-only Swift 6 local command metadata type
using the existing typed WorkspaceID, CommandID, DeviceID and Instant. Model
the documented delivery scopes explicitly, including localOnly. A local-only
command must not be eligible for cloud delivery. Guest metadata must not require
or fabricate an AccountGeneration, and local workspace identifiers must never
be treated as server authorization. Keep the existing server fast.end wire
envelope separate; do not imply this type implements persistence, sync, consent
or an outbox.

Provide meaningful tests of scope classification, nominal ID separation,
immutable/sendable use and guest local metadata, including prevention of
local-only cloud eligibility. Independent source review and separate tests are
required before moving to the next component.
