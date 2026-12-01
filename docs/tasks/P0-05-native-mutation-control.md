# P0-05 native SwiftUI mutation control

LEAD owns a paired native baseline and known-fault check against the reviewed
P0-06 study. SYSTEM reviews the exact patch and classification. QA reproduces
the paired test independently. Both builds use the same Xcode, simulator,
test and frozen sources. Apply the fault only in the isolated test copy.

Replace `destination == .today` with `destination != .today` in the Today
accessibility top inset condition. At the largest text setting this removes
the only End control from Today. The unmodified case must pass. The mutant
must compile, launch, execute the same test, and report the failed End
existence assertion. An unavailable simulator or failed build supplies no
kill. This control qualifies one native observable fault. Complete operator
inventory and phase approval remain pending.
