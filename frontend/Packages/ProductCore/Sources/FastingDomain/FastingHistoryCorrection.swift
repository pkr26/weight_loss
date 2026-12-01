import DomainTypes
import Foundation

/// Each proposal is an explicit replacement of timestamps for the current
/// session kind. It cannot implicitly start, end, delete or merge sessions.
public enum FastingHistoryCorrectionProposal: Equatable, Sendable {
    case activeStart(Instant)
    case completedInterval(start: Instant, end: Instant)
}

/// The expected value detects a changed local snapshot. It is not a persisted
/// revision, an authorization, or a concurrency/ABA guard.
public struct FastingHistoryCorrection: Equatable, Sendable {
    public let expected: FastingSession
    public let proposal: FastingHistoryCorrectionProposal
    public init(expected: FastingSession, proposal: FastingHistoryCorrectionProposal) {
        self.expected = expected; self.proposal = proposal
    }
}

public enum FastingHistoryCorrectionError: Error, Equatable, Sendable {
    case foreignWorkspace
    case missingSession
    case staleSession
    case wrongSessionState
    case targetEndOutOfRange
}

public extension FastingSessionHistory {
    /// Returns a validated replacement history without modifying this value.
    /// Observed time is caller-supplied; this does not validate clock integrity,
    /// clear a clock-review latch, resolve local DST ambiguity, or authorize a
    /// durable/concurrent write. A safe stopping action must remain available in
    /// future integration even if clock-dependent correction needs review.
    func applying(_ correction: FastingHistoryCorrection, observed: Instant) throws -> Self {
        let expected = correction.expected
        guard expected.workspaceID == workspaceID else { throw FastingHistoryCorrectionError.foreignWorkspace }
        guard let current = sessions.first(where: { $0.id == expected.id }) else { throw FastingHistoryCorrectionError.missingSession }
        guard current == expected else { throw FastingHistoryCorrectionError.staleSession }
        let start: Instant
        switch (current.state, correction.proposal) {
        case (.active, .activeStart(let proposed)): start = proposed
        case (.completed, .completedInterval(let proposed, _)): start = proposed
        default: throw FastingHistoryCorrectionError.wrongSessionState
        }
        if let target = current.targetSeconds {
            let (milliseconds, multiplyOverflow) = target.multipliedReportingOverflow(by: 1_000)
            let (end, addOverflow) = start.millisecondsSince1970.addingReportingOverflow(milliseconds)
            guard !multiplyOverflow, !addOverflow, Instant(millisecondsSince1970: end) != nil else {
                throw FastingHistoryCorrectionError.targetEndOutOfRange
            }
        }
        let candidate = try FastingSession.start(id: current.id, workspaceID: current.workspaceID,
                                                  at: start, observed: observed, targetSeconds: current.targetSeconds)
        let replacement: FastingSession
        switch (current.state, correction.proposal) {
        case (.active, .activeStart): replacement = candidate
        case (.completed(_, let reason), .completedInterval(_, let end)):
            replacement = try candidate.ending(at: end, observed: observed, reason: reason)
        default: throw FastingHistoryCorrectionError.wrongSessionState
        }
        // Existing interval validation permits adjacency and rejects overlaps,
        // including against an open-ended active interval.
        return try replacing(replacement)
    }
}
