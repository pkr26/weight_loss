import Foundation
import ProtectedLocalStore

func mustNotCompile() throws {
    _ = try ProtectedFixtureStore(syntheticDirectory: FileManager.default.temporaryDirectory,
                                  protectionCheck: { _ in })
}

func debugWriteMustNotCompile(_ store: ProtectedFixtureStore) async throws {
    try await store.writeSyntheticFixture(sequence: 1)
}
