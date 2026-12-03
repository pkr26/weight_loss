# P4-01 manual water additions and reporting-day totals

`P4-01-manual-water-day-total` starts at `ad278c5` under D048. The lead
implements the HabitsDomain component. Independent review and testing use
its final revision. The component contributes to `habits.water_log`,
`enh.water_history` and Q-HAB-02.

Represent explicit positive manual water additions in canonical millilitres.
Keep the event instant, captured zone, method and stable record identity.
Validate workspace and record identity before projecting the supplied facts.
Compute an exact total in the requested reporting zone. Missing additions
produce an absent total. Amount addition must reject a result outside the
canonical decimal range without rounding or converting through Double.
[Water records](../data-and-sync.md#44-habits-and-measurements)
· [Reporting days](../handoffs/P1-02-reporting-day-key.md)

Own the ProductCore manifest, exact Quantity addition, HabitsDomain package
target and tests, this brief, handoff and coordinated ledgers. Test reporting
zone changes, a DST boundary, missing days, duplicate and foreign records,
precision and overflow. Goals, imported water blending, durable logging and
atomic daily-total replacement remain separate. There is no schema migration
or clinical formula.
