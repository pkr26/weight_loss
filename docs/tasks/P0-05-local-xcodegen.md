# P0-05 restore the pinned Xcode project generator

Check the existing XcodeGen 2.46.0 pin against its official release archive and
binary hash. Run version and generate the synthetic native project in an
isolated copy. The reviewer examines origin, pin and output scope. The separate
tester independently checks the same pin and clean native build. Preserve the
tracked prototype project and existing release evidence.

This is a development dependency check. The production frontend project belongs
to P1-01, and backend tooling, CI qualification and the complete phase gate
remain separate.
