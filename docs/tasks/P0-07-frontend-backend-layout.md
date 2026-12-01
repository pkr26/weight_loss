# P0-07 frontend and backend repository layout

LEAD owns the repository boundary change. Separate agents review and test the
same revision. Implement the user's requested directories and update canonical
path ownership before future product targets are created. The Swift code
belongs under frontend with XcodeGen and its package graph, and Supabase
services and migrations belong under backend. Contracts stay at the root.

Verify both directories, all package ownership entries, validation of SwiftPM
target paths, and the local links. Keep historical evidence and the existing
native study paths intact. This layout task does not advance the P0 phase gate
or create a running product, database, or deployment.
