# P0-06 OS delivery of study links

LEAD owns the standalone NavigationStudy target settings, its root SwiftUI
receiver and the native link tests from baseline `43d46e1` plus the reviewed P0
worktree. IOS reviews and QA independently runs the same revision. The task
covers P0-NAV-08 and contributes synthetic evidence to Q-UX-02.

After a cold link, the current explicit layout choice remains required. The
study may apply the most recent session-only link after the choice. During a
warm link, the existing route allowlist and draft review govern navigation.
Malformed, record-ID and mutation-like links must preserve the open draft and
Meds mode. Scope registration to the synthetic prototype target and keep all
link input out of durable storage. The existing parser and production link
contract are outside this change. No migration is required.
