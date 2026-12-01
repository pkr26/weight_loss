import DomainTypes

func noReasonMustNotCompileAsWirePayload(end: Instant) {
    _ = FastEndPayload(endAt: end, endReason: nil)
}
