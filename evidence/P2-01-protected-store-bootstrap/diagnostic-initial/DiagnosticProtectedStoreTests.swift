import CryptoKit
import Foundation
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
@MainActor
final class DiagnosticProtectedStoreTests: XCTestCase {
    private func createParent() throws -> URL {
        let result = FileManager.default.temporaryDirectory.appendingPathComponent("independent-diagnostic-" + UUID().uuidString,
                                                                                   isDirectory: true)
        try FileManager.default.createDirectory(at: result, withIntermediateDirectories: false)
        // Intentionally retain this test-only directory until the disposable simulator is deleted.
        return result
    }

    private func snapshot(_ dir: URL) throws -> [String: String] {
        var result: [String: String] = [:]
        for name in ["SyntheticFixture.sqlite", "SyntheticFixture.sqlite-wal", "SyntheticFixture.sqlite-shm"] {
            let url = dir.appendingPathComponent(name)
            if FileManager.default.fileExists(atPath: url.path) {
                let bytes = try Data(contentsOf: url)
                result[name] = "\(bytes.count):" + SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
            } else {
                result[name] = "absent"
            }
        }
        return result
    }

    func testNoSecondOpenAndNoUnlinkObserveTeardown() async throws {
        let parent = try createParent()
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 307)
        print("DIAGNOSTIC before-nil \(try snapshot(dir))")
        instance = nil
        for milliseconds in [0, 10, 40, 100, 250, 500, 1000, 2000] {
            if milliseconds > 0 { try await Task.sleep(for: .milliseconds(milliseconds)) }
            print("DIAGNOSTIC after-nil-delay-\(milliseconds)ms \(try snapshot(dir))")
        }
    }

    func testImmediateReopenAroundPriorTeardown() async throws {
        var reopened = 0
        var busy = 0
        for iteration in 0..<15 {
            let parent = try createParent()
            let dir = parent.appendingPathComponent("fixture", isDirectory: true)
            var first: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
            try await first?.writeSyntheticFixture(sequence: iteration)
            first = nil
            do {
                let second = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
                let records = try await second.readSyntheticFixtureSequences()
                XCTAssertEqual(records, [iteration], "immediate reopen iteration \(iteration)")
                reopened += 1
            } catch ProtectedFixtureStoreError.busy {
                busy += 1
            } catch {
                XCTFail("immediate reopen iteration \(iteration) failed with \(error)")
            }
        }
        print("DIAGNOSTIC immediate-reopen successes=\(reopened) busy=\(busy)")
    }
}
#endif
