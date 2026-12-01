import DomainTypes
func illegal(_ workspace: WorkspaceID, _ command: CommandID, _ device: DeviceID, _ time: Instant) {
    _ = LocalCommandMetadata(workspaceID: command, commandID: workspace, deviceID: device, occurredAt: time, deliveryScope: .localOnly)
}
