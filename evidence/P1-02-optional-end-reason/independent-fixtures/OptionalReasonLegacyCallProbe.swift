import DomainTypes

func priorInitializer(end: Instant) -> FastEndPayload {
    FastEndPayload(endAt: end, endReason: .goal)
}
