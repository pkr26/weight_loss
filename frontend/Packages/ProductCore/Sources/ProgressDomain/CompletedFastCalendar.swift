import DomainTypes
import FastingDomain
import Foundation

public enum CompletedFastCalendarError: Error, Equatable, Sendable {
    case unrepresentableEndDay
}

public struct CompletedFastDay: Equatable, Sendable {
    public let day: DayKey
    public let sessions: [FastingSession]
    public let durationMilliseconds: Int64
}

public struct CompletedFastCalendar: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let days: [CompletedFastDay]

    public init(history: FastingSessionHistory, reportingTimeZone: TimeZone) throws {
        self.workspaceID = history.workspaceID
        var groups: [DayKey: (sessions: [FastingSession], duration: Int64)] = [:]
        for session in history.sessions.sorted(by: { $0.startedAt < $1.startedAt }) {
            guard case .completed(let end, _) = session.state,
                  let duration = try session.completedDurationMilliseconds() else { continue }
            guard let day = DayKey(containing: end, reportingTimeZone: reportingTimeZone) else {
                throw CompletedFastCalendarError.unrepresentableEndDay
            }
            groups[day, default: ([], 0)].sessions.append(session)
            // Validated sessions do not overlap, so summed duration is bounded by the Instant range.
            groups[day, default: ([], 0)].duration += duration
        }
        self.days = groups.map { day, group in
            CompletedFastDay(day: day, sessions: group.sessions, durationMilliseconds: group.duration)
        }.sorted { $0.day < $1.day }
    }

    public func day(_ day: DayKey) -> CompletedFastDay? {
        days.first { $0.day == day }
    }
}
