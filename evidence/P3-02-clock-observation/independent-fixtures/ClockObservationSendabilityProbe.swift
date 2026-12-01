import FastingDomain

func transfer(_ observation: FastingClockObservation) async -> FastingClockObservation {
    await Task.detached { observation }.value
}
