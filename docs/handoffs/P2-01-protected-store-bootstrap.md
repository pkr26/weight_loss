# P2-01 protected store bootstrap

The synthetic-only SwiftData bootstrap checks an app-private, Complete-protected
and backup-excluded location and disables managed CloudKit. It checks existing
SQLite files and sidecars, compares schema metadata and structural integrity on
a protected copy, and keeps the container and lock for the process lifetime.

Independent [security review](../../evidence/P2-01-protected-store-bootstrap/independent-review.md)
and [testing](../../evidence/P2-01-protected-store-bootstrap/independent-test.md)
passed for the bounded synthetic fixture. Tests include corruption and unknown
schema, process contention, forced process termination and actual app relaunch.
Simulator protection behavior, physical lock/backup, recovery of real data and
retention/cleanup of protected copies remain open; no real health data should be
put in this fixture. Some exploratory synthetic temporary directories were left
for OS cleanup because individual ownership was not recorded.
