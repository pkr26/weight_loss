# P0-05 planning-validator input closure

Baseline `cf9d1ce`. The lead owns the Python mutation input inventory and
admission checks. Review and testing are independent on the final revision.

The planning validator reads all Markdown under docs. The earlier plan
listed an outdated subset. Declare the recursive document inputs in the
plan. Fingerprint their exact paths and contents when running, and resolve
that same file set when assessing a report. Reject missing mounts, out of
workspace matches, stale contents, new matches and removed matches.
Preserve existing explicit file-only plans and keep the observer pinned.

Retain the report for its original snapshot. Future whole-phase evidence
uses a frozen source tree with the candidate status, backlog, generated map,
actual nonphysical acceptance evidence and existing link target paths.
The validator checks many targets only for existence and does not need
their contents in its mutation input set.
