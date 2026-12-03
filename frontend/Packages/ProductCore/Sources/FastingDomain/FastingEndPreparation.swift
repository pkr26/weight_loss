import DomainTypes

/// Associates clock evidence with the exact supplied session snapshot.
public struct FastingSessionClockReview: Equatable, Sendable {
    public let session: FastingSession
    public let latch: FastingClockReviewLatch

    public init?(session: FastingSession, latch: FastingClockReviewLatch) {
        guard session.state == .active, latch.startedAt == session.startedAt,
              latch.targetSeconds == session.targetSeconds else { return nil }
        self.session = session
        self.latch = latch
    }
}

public enum FastingEndProposal: Equatable, Sendable {
    case ready(FastEndPayload)
    case needsTimeReview(reason: FastEndReason?)
}

/// The user's stop request and its proposed outcome before any write.
public struct FastingEndPreparation: Equatable, Sendable {
    public let expectedSession: FastingSession
    public let observedAt: Instant
    public let proposal: FastingEndProposal

    public init(session: FastingSession, observedAt: Instant, reason: FastEndReason? = nil,
                clockReview: FastingSessionClockReview?) throws {
        guard session.state == .active else { throw FastingSessionError.alreadyCompleted }
        self.expectedSession = session
        self.observedAt = observedAt

        guard let clockReview, clockReview.session == session,
              let reading = try? clockReview.latch.observing(observedAt), reading.state == .monitoring,
              (try? session.ending(at: observedAt, observed: observedAt, reason: reason)) != nil else {
            self.proposal = .needsTimeReview(reason: reason)
            return
        }

        self.proposal = .ready(FastEndPayload(endAt: observedAt, endReason: reason))
    }
}
