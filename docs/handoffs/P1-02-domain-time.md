# P1-02 domain time

ProductCore provides a UTC millisecond `Instant` and an injectable `Clock`.
The proposed shared fixture profile is versioned to 0.2.0. It specifies years
0001–9999 and seconds 00–59, matching both Swift and the existing Python
validator. The earlier schema admitted leap-second text that Python rejected.
[Decision D042](../decisions.md) records the compatibility choice.

Independent review passed. A separate tester checked all existing fixtures and
239,976 month-boundary dates against Python's Gregorian calendar, along with
invalid and pre-epoch cases. [Review](../../evidence/P1-02-domain-time/independent-review.json) · [Test evidence](../../evidence/P1-02-domain-time/independent-test.txt)

The schema narrowing requires future consumers to adopt profile 0.2.0 and
enforce date-time format and real calendar validation. The existing P0 mutation
reports that fingerprint these contract files must be refreshed before P0 closes.
