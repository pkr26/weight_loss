import DomainTypes
func illegal(_ metadata: inout LocalCommandMetadata) {
    metadata.deliveryScope = .appSync
}
