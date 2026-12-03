import DomainTypes
import Foundation

public enum ManualWaterAdditionMethod: Equatable, Sendable {
    case quickAdd, enteredAmount
}

public struct ManualWaterAddition: Equatable, Sendable {
    public let id: RecordID
    public let workspaceID: WorkspaceID
    public let occurredAt: Instant
    public let eventTimeZoneID: String
    public let volume: Quantity<QuantityDimensions.WaterVolume>
    public let method: ManualWaterAdditionMethod

    public init?(id: RecordID, workspaceID: WorkspaceID, occurredAt: Instant, eventTimeZone: TimeZone,
                 volume: Quantity<QuantityDimensions.WaterVolume>, method: ManualWaterAdditionMethod) {
        guard volume.value > 0 else { return nil }
        self.id = id
        self.workspaceID = workspaceID
        self.occurredAt = occurredAt
        self.eventTimeZoneID = eventTimeZone.identifier
        self.volume = volume
        self.method = method
    }
}

public enum ManualWaterHistoryError: Error, Equatable, Sendable {
    case foreignWorkspace, duplicateRecord, unrepresentableReportingDay, totalOutOfRange
}

/// Supplied nondeleted manual additions for one workspace.
public struct ManualWaterHistory: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let additions: [ManualWaterAddition]

    public init(workspaceID: WorkspaceID, additions: [ManualWaterAddition] = []) throws {
        guard additions.allSatisfy({ $0.workspaceID == workspaceID }) else {
            throw ManualWaterHistoryError.foreignWorkspace
        }
        guard Set(additions.map(\.id)).count == additions.count else {
            throw ManualWaterHistoryError.duplicateRecord
        }
        self.workspaceID = workspaceID
        self.additions = additions
    }

    /// Nil means the day has no recorded manual additions.
    public func recordedVolume(on day: DayKey, reportingTimeZone: TimeZone) throws -> Quantity<QuantityDimensions.WaterVolume>? {
        var total: Quantity<QuantityDimensions.WaterVolume>?
        for addition in additions {
            guard let recordedDay = DayKey(containing: addition.occurredAt, reportingTimeZone: reportingTimeZone) else {
                throw ManualWaterHistoryError.unrepresentableReportingDay
            }
            guard recordedDay == day else { continue }
            if let previous = total {
                guard let sum = previous.adding(addition.volume) else { throw ManualWaterHistoryError.totalOutOfRange }
                total = sum
            } else {
                total = addition.volume
            }
        }
        return total
    }
}
