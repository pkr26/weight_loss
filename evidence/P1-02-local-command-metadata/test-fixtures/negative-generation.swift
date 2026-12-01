import DomainTypes
func illegal(_ metadata: LocalCommandMetadata, _ aggregate: RecordID, _ precondition: FastEndPrecondition, _ payload: FastEndPayload) {
    _ = FastEndCommand(commandID: metadata.commandID, deviceID: metadata.deviceID, accountGeneration: metadata.workspaceID, aggregateID: aggregate, occurredAt: metadata.occurredAt, precondition: precondition, payload: payload)
}
