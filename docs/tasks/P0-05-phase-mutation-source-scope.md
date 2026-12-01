# P0-05 required mutation source inventory

Baseline `e6f8c8d`. The lead owns the required P0 source inventory and the
mixed gate's admission check. Separate independent code review and testing
evaluate the same revision.

Require the eight executable Python prerequisite, validation and renderer
sources, five Swift model and receipt sources, three SwiftUI and native
wrapper sources, and the interactive browser map. Test fixtures and their
harnesses are evidence inputs. P1 and later product source is outside
P0's implementation scope. The executor's explicit inventory requires
both native SwiftUI and host model coverage. An approved Swift-only report
covering just the host component cannot fulfill it.

Check that gate rejects a missing source even if the combined plan and its
subset reports are structurally valid and independently pinned by the
synthetic approval fixture. Preserve the strict pooled threshold and all
current native, product and external acceptance states.
