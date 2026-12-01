# P0-05 pinned Supabase Swift SDK build

Verify the previously resolved Supabase Swift 2.55.6 dependency graph in a
synthetic, isolated Swift package. Compile an import and a type reference with
Xcode 27.2 for generic iOS and watchOS. Preserve the approved eight-pin graph
and its deployment target declarations. The probe makes no service request.

The independent reviewer checks the fixture and pins. A distinct tester builds
both destinations from the same fixture and verifies unchanged package pins.
This is a build compatibility check for O014. Actual hosted CI, device runtime
behavior and product backend integration retain their separate requirements.
