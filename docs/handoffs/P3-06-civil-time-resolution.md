# P3-06 local civil-time resolution

The bounded resolver maps entered local date and time fields in a named time
zone to supported, exact-round-trip instant and offset choices. It rejects
invalid input and returns no candidate for nonexistent or unsupported local
times. A choice is bound to its fields, zone and candidate set and rechecked
before confirmation; it does not silently normalize daylight-saving gaps.
Independent [review](../../evidence/P3-06-civil-time-resolution/independent-review.md)
and [testing](../../evidence/P3-06-civil-time-resolution/independent-test.md)
passed. Host and iOS simulator suites each passed 79 tests, with additional
transition, historical-offset and stale-choice fixtures. Watch simulator
Release built successfully.

The resolver has an explicit supported offset range; an empty result does not
prove that an arbitrary zone or historical time is globally nonexistent. Its
time-zone version check is not an anti-rollback guarantee. The correction UI,
persistence, clock-review authorization, actual rules-update behavior and
physical-device performance remain open.
