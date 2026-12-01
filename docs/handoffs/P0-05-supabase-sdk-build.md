# P0-05 pinned Supabase Swift SDK build

Supabase Swift 2.55.6 and its seven transitive pins compiled under Xcode 27.2
with the iOS and watchOS 27.2 SDKs. The Release probe emitted real modules for
`arm64-apple-ios18.0`, `arm64-apple-watchos11.0`, and
`arm64_32-apple-watchos11.0`. The independent tester built in a separate
scratch workspace and checked each checkout revision against the original
lockfile. [Independent test](../../evidence/P0-05-supabase-sdk-build/independent-test.txt) · [Independent review](../../evidence/P0-05-supabase-sdk-build/independent-review.json)

The isolated source references `SupabaseClient.self` without constructing a
client. This verifies the selected SDK's compilation at the deployment targets
for O014. Hosted CI, runtime compatibility on devices, and backend integration
remain separate. No product source or production setup changed.
