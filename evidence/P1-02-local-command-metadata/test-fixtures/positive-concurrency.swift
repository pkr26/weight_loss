import DomainTypes
func passAcrossTask(_ metadata: LocalCommandMetadata) async -> LocalCommandMetadata {
    await Task.detached { metadata }.value
}
