import DomainTypes
import Foundation
import ProtectedLocalStore

func atomicFixtureMustNotCompile(_ metadata: LocalCommandMetadata, _ record: RecordID) throws {
    _ = SyntheticMutation(metadata: metadata, recordID: record, value: 1)
    _ = try SyntheticAtomicCommandStore(syntheticDirectory: FileManager.default.temporaryDirectory)
}
