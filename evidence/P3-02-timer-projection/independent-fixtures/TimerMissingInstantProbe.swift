import FastingDomain

func missingInputMustNotCompile() throws {
    _ = try FastingTimerProjection.project(start: nil, observed: nil)
}
