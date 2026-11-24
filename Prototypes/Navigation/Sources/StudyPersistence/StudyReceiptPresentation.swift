import Foundation
import NavigationState

public enum StudyReceiptStatus: Equatable, Sendable {
    case notLoaded, loading, missing, restored, saving, saved, resetting, resetConfirmed
    case corrupt, futureVersion, unavailable, stale, cancelledUnknown
}

public enum StudyReceiptEffect: Equatable, Sendable { case none, dismissReturn, ignored }

private enum StudyReceiptPurpose: Sendable { case load, dismissal, reset }

public struct StudyReceiptOperation: Sendable {
    fileprivate let token: UUID
    fileprivate let studyIdentity: Int
    fileprivate let purpose: StudyReceiptPurpose
    fileprivate let resetGeneration: UUID?
    fileprivate let expectedGeneration: UUID?
    fileprivate let priorGeneration: UUID?
}

public struct StudyReceiptPendingWrite: Sendable {
    public let operation: StudyReceiptOperation
    public let command: StudyReceiptWrite
}

/// Pure receipt UI state; no IO, history, draft text or clinical preference lives here.
public struct StudyReceiptPresentation: Sendable {
    public private(set) var studyIdentity: Int
    public private(set) var status: StudyReceiptStatus = .notLoaded
    public private(set) var confirmedDismissal: Bool?
    private var generation: UUID?
    private var revision: StudyReceiptRevision?
    private var activeToken: UUID?

    public init(studyIdentity: Int = 0) {
        self.studyIdentity = studyIdentity
    }

    public var canDismissOnDevice: Bool {
        [.missing, .restored, .saved, .resetConfirmed].contains(status) && revision != nil
    }

    public mutating func beginLoad() -> StudyReceiptOperation {
        confirmedDismissal = nil
        status = .loading
        return operation(purpose: .load)
    }

    @discardableResult
    public mutating func completeLoad(_ result: StudyReceiptRead, for operation: StudyReceiptOperation) -> StudyReceiptEffect {
        guard matches(operation), operation.purpose == .load else { return .ignored }
        activeToken = nil
        revision = result.revision
        switch result {
        case .missing:
            generation = nil
            confirmedDismissal = nil
            status = .missing
        case let .loaded(receipt, _):
            generation = receipt.generation
            confirmedDismissal = receipt.returnCardDismissed
            status = .restored
            return receipt.returnCardDismissed ? .dismissReturn : .none
        case .corrupt: generation = nil; status = .corrupt
        case .futureVersion: generation = nil; status = .futureVersion
        case .unavailable: generation = nil; status = .unavailable
        }
        return .none
    }

    public mutating func beginDismissal() -> StudyReceiptPendingWrite? {
        guard canDismissOnDevice, let revision else { return nil }
        let nextGeneration = generation ?? UUID()
        generation = nextGeneration
        confirmedDismissal = nil
        status = .saving
        let operation = operation(purpose: .dismissal, expectedGeneration: nextGeneration)
        return StudyReceiptPendingWrite(operation: operation, command: .dismissal(generation: nextGeneration, expecting: revision))
    }

    public mutating func beginReset(studyIdentity: Int) -> StudyReceiptOperation {
        let prior = generation
        self.studyIdentity = studyIdentity
        let next = UUID()
        generation = next
        revision = nil
        confirmedDismissal = nil
        status = .resetting
        return operation(purpose: .reset, resetGeneration: next, expectedGeneration: next, priorGeneration: prior)
    }

    public mutating func prepareReset(_ result: StudyReceiptRead, for operation: StudyReceiptOperation) -> StudyReceiptPendingWrite? {
        guard matches(operation), operation.purpose == .reset, let generation = operation.resetGeneration else { return nil }
        guard let revision = result.revision else {
            activeToken = nil
            status = .unavailable
            return nil
        }
        return StudyReceiptPendingWrite(operation: operation, command: .reset(generation: generation, expecting: revision, priorGeneration: operation.priorGeneration))
    }

    @discardableResult
    public mutating func completeWrite(_ result: StudyReceiptWriteResult, for operation: StudyReceiptOperation) -> StudyReceiptEffect {
        guard matches(operation), operation.purpose != .load else { return .ignored }
        activeToken = nil
        switch result {
        case let .saved(receipt, revision):
            guard receipt.generation == operation.expectedGeneration,
                  receipt.returnCardDismissed == (operation.purpose == .dismissal)
            else {
                self.revision = nil
                confirmedDismissal = nil
                status = .stale
                return .none
            }
            self.revision = revision
            generation = receipt.generation
            confirmedDismissal = receipt.returnCardDismissed
            status = operation.resetGeneration == nil ? .saved : .resetConfirmed
            return receipt.returnCardDismissed ? .dismissReturn : .none
        case .stale: status = .stale
        case .cancelled: status = .cancelledUnknown
        case .unavailable: status = .unavailable
        }
        revision = nil
        confirmedDismissal = nil
        return .none
    }

    public mutating func cancelWaiting() {
        activeToken = nil
        revision = nil
        confirmedDismissal = nil
        status = .cancelledUnknown
    }

    public mutating func protectNewEphemeralChoice() {
        if [.loading, .saving, .resetting].contains(status) {
            cancelWaiting()
        }
    }

    private mutating func operation(purpose: StudyReceiptPurpose, resetGeneration: UUID? = nil,
                                    expectedGeneration: UUID? = nil, priorGeneration: UUID? = nil) -> StudyReceiptOperation
    {
        let token = UUID()
        activeToken = token
        return StudyReceiptOperation(token: token, studyIdentity: studyIdentity, purpose: purpose,
                                     resetGeneration: resetGeneration, expectedGeneration: expectedGeneration, priorGeneration: priorGeneration)
    }

    private func matches(_ operation: StudyReceiptOperation) -> Bool {
        operation.token == activeToken && operation.studyIdentity == studyIdentity
    }
}
