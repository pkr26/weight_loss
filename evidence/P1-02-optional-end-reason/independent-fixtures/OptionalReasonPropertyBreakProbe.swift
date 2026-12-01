import DomainTypes

func priorNonoptionalRead(_ payload: FastEndPayload) -> FastEndReason {
    payload.endReason
}
