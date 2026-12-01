import DomainTypes
import FastingDomain

func projectAcrossTask(start: Instant, observed: Instant) async throws -> FastingTimerProjection {
    try await Task.detached {
        try FastingTimerProjection.project(start: start, observed: observed)
    }.value
}
