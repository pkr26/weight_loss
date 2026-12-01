# Running timer presentation

`RunningTimerFeature` is a standalone SwiftUI component driven by a supplied
`FastingTimerProjection` or an explicit clock-review state. It creates no timer,
fast, persistence, recommendation or eligibility decision, and it is not wired
into the application. The caller owns refresh, the clock-review latch and the
End action. End remains available in every displayed state; an uncertain end
instant still needs the separately designed review workflow.

Elapsed display truncates fractional seconds; positive remaining time rounds up
so it does not show zero before the supplied projection reports the target
reached. A missing target shows an unavailable state. VoiceOver receives a
localized wide duration with named units. Labels use package localization
resources; English is the only supplied language in this component. No continuous
animation is used, including when Reduce Motion is enabled.

The previews and tests use synthetic values. Simulator rendering and automation
do not replace a physical VoiceOver walkthrough, real-data protection, app
integration, clinical review or P2/P3 phase gates.

# Fasting history correction presentation

`FastingCorrectionFeature` is a standalone proposal editor. It does not write,
start or end a session, and it is not connected to the application. It displays
current and proposed Gregorian local times in the caller-supplied named zone,
retains and displays original seconds and milliseconds, and requires an
explicit offset selection even for a single supported occurrence. The reviewed
civil resolver rejects unsupported or nonexistent times and may return an
incomplete set outside its documented offset/year bounds; no uniqueness is
claimed. Selection and confirmation are checked off the main thread. Editing a
field or changing the zone invalidates the previous choice. The user sees a
proposal, not a success or saved message.

The caller supplies the current history, observation, zone, clock-review state
and a revision token. The screen refuses stale snapshots and invalid intervals,
and invalidates pending asynchronous work on input changes. It keeps a locally
observed clock warning sticky and leaves End available whenever the supplied
history contains an active fast, even when editing a different completed fast.
The End callback belongs to that active fast and remains caller-owned.
View recreation can lose this local latch: integration must durably bind and
enforce the actual clock review to the correct workspace and session, and keep
safe stopping available. Before any durable commit, integration must obtain a
fresh observation, verify the current revision and history, re-resolve the
selected zone/offset and respect the actual clock-review state. This screen
cannot establish that its caller's revision is authoritative or detect an ABA
change hidden from it. It does not handle recovery of an uncertain end instant.

Labels are localization-ready with English supplied; other translations,
non-Gregorian date entry, physical VoiceOver and real-device testing remain
open. All fixtures and tests are synthetic. No clinical, eligibility, durable
storage, sync or phase-completion claim is made.

# Fasting history list

`FastingHistoryFeature` displays only the supplied workspace history, newest
start first, and opens the standalone correction editor on an explicit row
selection. Empty, active and completed states are represented without sample
data or inferred stops. Displayed timestamps use the supplied named time zone,
with seconds, milliseconds and the actual numeric offset. The caller receives
at most one correction proposal per opening; a proposal is not a saved change.

A selected session and its whole supplied history/revision are captured. Any
observed change to that snapshot latches a stale state: the draft is retained
but unavailable, and the user must return and explicitly reopen a current row.
The warning is sticky for this view's lifetime, including when it was observed
on the list before opening an editor. Reconstructing the view can discard that
local warning; the integrating caller must bind and enforce its actual durable
clock latch to the appropriate workspace/session. The End action identifies
the active session in the latest supplied history, including while editing a
completed fast or reviewing stale data. The caller must revalidate that identity
against its live store and keep safe stopping available.

The supplied history, revision, clock state and observation are not themselves
proof of authorization, a concurrency/ABA guard or a durable commit. The caller
must obtain fresh values and revalidate proposals and zone rules at commit.
This component is not connected to the app, persistence, sync or real data.
Its English strings are localization-ready; translation and physical-device
VoiceOver remain open. Tests and previews use synthetic data only.
