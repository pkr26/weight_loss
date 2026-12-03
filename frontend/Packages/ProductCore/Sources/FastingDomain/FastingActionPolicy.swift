import DomainTypes

public enum FastingAction: Equatable, Sendable {
    case start, changeTarget, recommend, plan, reminder, restrictionFocusedChallenge
    case end, manualNonFasting
}

public enum FastingActionUnavailableReason: Equatable, Sendable {
    case qualifiedReviewRequired
    case historyUnavailable
    case noActiveSession
}

public enum FastingActionAvailability: Equatable, Sendable {
    case available
    case endActiveSession(RecordID)
    case unavailable(FastingActionUnavailableReason)
}

public enum FastingActionPolicy {
    /// Resolve action availability while qualified policy is absent.
    /// A nil history represents an unavailable workspace read.
    public static func whileReviewIsPending(
        _ action: FastingAction,
        history: FastingSessionHistory?
    ) -> FastingActionAvailability {
        switch action {
        case .manualNonFasting:
            return .available
        case .start, .changeTarget, .recommend, .plan, .reminder, .restrictionFocusedChallenge:
            return .unavailable(.qualifiedReviewRequired)
        case .end:
            guard let history else { return .unavailable(.historyUnavailable) }
            guard let active = history.sessions.first(where: { $0.state == .active }) else {
                return .unavailable(.noActiveSession)
            }
            return .endActiveSession(active.id)
        }
    }
}
