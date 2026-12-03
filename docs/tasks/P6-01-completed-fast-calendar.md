# P6-01 completed fasting calendar by reporting day

`P6-01-completed-fast-calendar` starts at `a715411` under D048. The lead
owns ProgressDomain and separate code review and testing use one final
revision. The work contributes to `progress.calendar` and
`progress.recent_fasts`.

Project completed records from a validated scoped history onto the day
containing their actual end, using the supplied reporting zone. Count a
completed interval once even when it crosses midnight. Use timestamps for
duration, exclude active sessions, and keep missing days absent. Preserve
the original record identities and produce stable ordering across source
order changes. The existing history and DayKey are the local dependencies.
[Calendar rules](../architecture.md#7-time-calendar-and-units)

Own the ProductCore manifest, ProgressDomain target and tests, this brief,
handoff, evidence and shared ledgers. Verify time-zone regrouping, exact
durations, impossible reporting dates, absence and deterministic order.
Cloud correction, durable history readers, presentation and physical-device
testing remain with their existing components. No migration is required.
