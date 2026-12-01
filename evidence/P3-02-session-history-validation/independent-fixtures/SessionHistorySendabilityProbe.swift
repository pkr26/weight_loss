import FastingDomain

func transfer(_ history: FastingSessionHistory) async -> FastingSessionHistory {
    await Task.detached { history }.value
}
