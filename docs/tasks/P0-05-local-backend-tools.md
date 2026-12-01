# P0-05 local backend CLI preflight

Use the previously observed Supabase CLI v2.118.0 and the pinned Deno v2.9.8.
Verify official archives before running either. In a scratch directory, test
local Supabase configuration generation and Deno type checking and tests for
a synthetic contract fixture. A separate agent reviews the tool scope and
another repeats the checks.

No new production dependency is selected by this preflight. It leaves
container-backed startup, actual gateway and database behavior, and the full
P0 phase gate separate.
