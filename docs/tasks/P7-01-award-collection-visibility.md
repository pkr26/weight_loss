# P7-01 earned award collection visibility

`P7-01-award-collection-visibility` starts at `92f2e49` under D048. The lead
owns MotivationDomain. Independent review and testing use one final
revision. This contributes to `motivation.achievement_gallery`,
`motivation.achievement_integrity` and `enh.award_visibility`.

Represent supplied earned facts separately from mutable visibility. Hide and
show an award without changing its identity, earned instant or retained
evidence. Retained history with removed supporting details must expose no
supporting IDs. Reject foreign workspace values, duplicate award IDs and
duplicate rule/version/milestone awards.
[Achievement contract](../data-and-sync.md#45-motivation-challenges-and-content)

Own the ProductCore manifest, MotivationDomain and tests, this brief,
handoff, evidence and coordinated ledgers. Test hiding and unhiding, removed
support, duplicate identity and version behavior. The inputs are supplied
earned facts. Qualification, reviewed catalog, committed events, actual
erasure and social visibility remain with their owning components. No schema
migration is required.
