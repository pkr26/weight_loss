import DomainTypes

/// Associates clock evidence with the exact supplied session snapshot.
public struct FastingSessionClockReview: Equatable, Sendable {
    public let session: FastingSession
    private let latch: FastingClockReviewLatch

    public var state: FastingClockReviewState { latch.state }

    public init(session: FastingSession, observedAt: Instant) throws {
        guard session.state == .active else { throw FastingSessionError.alreadyCompleted }
        let latch = try FastingClockReviewLatch(startedAt: session.startedAt, observed: observedAt,
                                                 targetSeconds: session.targetSeconds)
        self.init(session: session, latch: latch)
    }

    private init(session: FastingSession, latch: FastingClockReviewLatch) {
        self.session = session
        self.latch = latch
    }

    public func observing(_ observedAt: Instant) throws -> Self {
        Self(session: session, latch: try latch.observing(observedAt))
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
    public let clockReviewAfterObservation: FastingSessionClockReview?

    public init(session: FastingSession, observedAt: Instant, reason: FastEndReason? = nil,
                clockReview: FastingSessionClockReview?) throws {
        guard session.state == .active else { throw FastingSessionError.alreadyCompleted }
        self.expectedSession = session
        self.observedAt = observedAt

        guard let clockReview, clockReview.session == session else {
            self.clockReviewAfterObservation = nil
            self.proposal = .needsTimeReview(reason: reason)
            return
        }
        let reading = try? clockReview.observing(observedAt)
        self.clockReviewAfterObservation = reading ?? clockReview
        guard reading?.state == .monitoring,
              (try? session.ending(at: observedAt, observed: observedAt, reason: reason)) != nil else {
            self.proposal = .needsTimeReview(reason: reason)
            return
        }

        self.proposal = .ready(FastEndPayload(endAt: observedAt, endReason: reason))
    }
}
