import FastingDomain

func transfer(_ session: FastingSession) async -> FastingSession {
    await Task.detached { session }.value
}
