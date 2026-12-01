#if DEBUG
import DomainTypes
import Foundation
import SwiftData
import XCTest
@testable import ProtectedLocalStore

private enum AlienAtomicSchema: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [Alien.self] }
    @Model final class Alien {
        var value: String
        init(value: String) { self.value = value }
    }
}

@MainActor
final class SyntheticAtomicCommandStoreTests: XCTestCase {
    private struct IDs {
        let workspace = WorkspaceID(rawValue: UUID())!
        let device = DeviceID(rawValue: UUID())!
        let record = RecordID(rawValue: UUID())!
        let instant = Instant(millisecondsSince1970: 1_700_000_000_000)!
    }

    private func fixtureDirectory() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_P2_ATOMIC_TEST_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? FileManager.default.temporaryDirectory
        let parent = root.appendingPathComponent("synthetic-atomic-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent.appendingPathComponent("store", isDirectory: true)
    }

    private func command(_ ids: IDs, commandID: CommandID = CommandID(rawValue: UUID())!,
                         scope: LocalDeliveryScope = .localOnly, value: Int64 = 42) -> SyntheticMutation {
        SyntheticMutation(metadata: LocalCommandMetadata(workspaceID: ids.workspace, commandID: commandID,
                                                         deviceID: ids.device, occurredAt: ids.instant,
                                                         deliveryScope: scope),
                          recordID: ids.record, value: value)
    }

    func testLocalOnlyAndSyntheticRemoteScopesCommitTogether() async throws {
        let ids = IDs()
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        let local = command(ids)
        let localResult = try await store.commit(local)
        XCTAssertEqual(localResult, .applied)
        var state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state, SyntheticTransactionSnapshot(value: 42, receiptCount: 1, outboxCount: 0))
        let scopes = LocalDeliveryScope.allCases.filter { $0 != .localOnly }
        for (index, scope) in scopes.enumerated() {
            let result = try await store.commit(command(ids, scope: scope, value: Int64(index)))
            XCTAssertEqual(result, .applied)
        }
        state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state.value, Int64(scopes.count - 1))
        XCTAssertEqual(state.receiptCount, scopes.count + 1)
        XCTAssertEqual(state.outboxCount, scopes.count)
    }

    func testPreSaveFailuresRollbackAllStagedChangesAndContextCanBeReused() async throws {
        let ids = IDs()
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        _ = try await store.commit(command(ids, value: 7))
        let points: [SyntheticFailurePoint] = [.afterRecord, .afterReceipt, .afterOutbox, .beforeSave]
        for point in points {
            do {
                _ = try await store.commit(command(ids, scope: .appSync, value: 99), injecting: point)
                XCTFail("Expected the synthetic pre-save fault.")
            } catch {
                XCTAssertEqual(error as? SyntheticTransactionError, .injectedFailure)
            }
            let state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
            XCTAssertEqual(state, SyntheticTransactionSnapshot(value: 7, receiptCount: 1, outboxCount: 0))
        }
        let final = try await store.commit(command(ids, scope: .appSync, value: 8))
        XCTAssertEqual(final, .applied)
        let state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state, SyntheticTransactionSnapshot(value: 8, receiptCount: 2, outboxCount: 1))
    }

    func testSaveAttemptFailureIsIndeterminateAndAfterSaveRemainsCommitted() async throws {
        let ids = IDs()
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        let beforeSave = command(ids, scope: .appSync, value: 4)
        do {
            _ = try await store.commit(beforeSave, injecting: .simulatedSaveFailure)
            XCTFail("Expected an indeterminate save error.")
        } catch { XCTAssertEqual(error as? SyntheticTransactionError, .indeterminate) }
        let before = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(before, SyntheticTransactionSnapshot(value: nil, receiptCount: 0, outboxCount: 0))
        let afterSave = command(ids, scope: .appSync, value: 9)
        do {
            _ = try await store.commit(afterSave, injecting: .afterSave)
            XCTFail("Expected an indeterminate post-save error.")
        } catch { XCTAssertEqual(error as? SyntheticTransactionError, .indeterminate) }
        let after = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(after, SyntheticTransactionSnapshot(value: 9, receiptCount: 1, outboxCount: 1))
        let retried = try await store.commit(afterSave)
        XCTAssertEqual(retried, .replayed)
    }

    func testActualSwiftDataSaveFailureIsIndeterminateAndDoesNotExposeStagedChanges() async throws {
        let sourceDirectory = try fixtureDirectory()
        let source = try SyntheticAtomicCommandStore(syntheticDirectory: sourceDirectory)
        let sourceIDs = IDs()
        _ = try await source.commit(command(sourceIDs))
        let destination = try fixtureDirectory()
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: false)
        for name in ["fixture.version", "AtomicFixture.sqlite", "AtomicFixture.sqlite-wal", "AtomicFixture.sqlite-shm"] {
            let input = sourceDirectory.appendingPathComponent(name)
            guard FileManager.default.fileExists(atPath: input.path) else { continue }
            try FileManager.default.copyItem(at: input, to: destination.appendingPathComponent(name))
        }
        let readOnly = try SyntheticAtomicCommandStore(syntheticDirectory: destination, allowsSave: false)
        let ids = IDs()
        do {
            _ = try await readOnly.commit(command(ids, scope: .appSync, value: 81))
            XCTFail("A SwiftData store configured not to save must not report success.")
        } catch { XCTAssertEqual(error as? SyntheticTransactionError, .indeterminate) }
        let state = try await readOnly.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state, SyntheticTransactionSnapshot(value: nil, receiptCount: 0, outboxCount: 0))
        withExtendedLifetime(source) {}
    }

    func testReplayIsIdempotentAndEverySemanticChangeConflicts() async throws {
        let ids = IDs()
        let commandID = CommandID(rawValue: UUID())!
        let original = command(ids, commandID: commandID)
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        let first = try await store.commit(original)
        let replay = try await store.commit(original)
        XCTAssertEqual(first, .applied)
        XCTAssertEqual(replay, .replayed)
        let otherWorkspace = WorkspaceID(rawValue: UUID())!
        let otherDevice = DeviceID(rawValue: UUID())!
        let otherRecord = RecordID(rawValue: UUID())!
        let otherTime = Instant(millisecondsSince1970: ids.instant.millisecondsSince1970 + 1)!
        let variants: [SyntheticMutation] = [
            command(ids, commandID: commandID, scope: .appSync),
            command(ids, commandID: commandID, value: 43),
            SyntheticMutation(metadata: LocalCommandMetadata(workspaceID: otherWorkspace, commandID: commandID, deviceID: ids.device,
                                                             occurredAt: ids.instant, deliveryScope: .localOnly), recordID: ids.record, value: 42),
            SyntheticMutation(metadata: LocalCommandMetadata(workspaceID: ids.workspace, commandID: commandID, deviceID: otherDevice,
                                                             occurredAt: ids.instant, deliveryScope: .localOnly), recordID: ids.record, value: 42),
            SyntheticMutation(metadata: LocalCommandMetadata(workspaceID: ids.workspace, commandID: commandID, deviceID: ids.device,
                                                             occurredAt: otherTime, deliveryScope: .localOnly), recordID: ids.record, value: 42),
            SyntheticMutation(metadata: original.metadata, recordID: otherRecord, value: 42)
        ]
        for variant in variants {
            do {
                _ = try await store.commit(variant)
                XCTFail("Conflicting command ID must be rejected.")
            } catch { XCTAssertEqual(error as? SyntheticTransactionError, .conflictingCommand) }
        }
        let state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state, SyntheticTransactionSnapshot(value: 42, receiptCount: 1, outboxCount: 0))
    }

    func testConcurrentIdenticalRequestsProduceOneMutationAndOneReceipt() async throws {
        let ids = IDs()
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        let value = command(ids, scope: .appSync)
        let results = try await withThrowingTaskGroup(of: SyntheticCommitResult.self) { group in
            for _ in 0..<12 { group.addTask { try await store.commit(value) } }
            var collected: [SyntheticCommitResult] = []
            for try await result in group { collected.append(result) }
            return collected
        }
        XCTAssertEqual(results.filter { $0 == .applied }.count, 1)
        XCTAssertEqual(results.filter { $0 == .replayed }.count, 11)
        let state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertEqual(state, SyntheticTransactionSnapshot(value: 42, receiptCount: 1, outboxCount: 1))
    }

    func testConcurrentConflictingRequestsApplyOnlyOne() async throws {
        let ids = IDs()
        let store = try SyntheticAtomicCommandStore(syntheticDirectory: fixtureDirectory())
        let shared = CommandID(rawValue: UUID())!
        let variants = [command(ids, commandID: shared, scope: .appSync, value: 11),
                        command(ids, commandID: shared, scope: .appSync, value: 12)]
        let outcomes = await withTaskGroup(of: String.self) { group in
            for variant in variants {
                group.addTask {
                    do { _ = try await store.commit(variant); return "applied" }
                    catch SyntheticTransactionError.conflictingCommand { return "conflict" }
                    catch { return "unexpected" }
                }
            }
            var values: [String] = []
            for await value in group { values.append(value) }
            return values.sorted()
        }
        XCTAssertEqual(outcomes, ["applied", "conflict"])
        let state = try await store.snapshot(workspaceID: ids.workspace, recordID: ids.record)
        XCTAssertTrue(state.value == 11 || state.value == 12)
        XCTAssertEqual(state.receiptCount, 1)
        XCTAssertEqual(state.outboxCount, 1)
    }

    func testAlienSchemaWithExpectedMarkerIsRejectedWithoutChangingOriginalFiles() throws {
        let source = try fixtureDirectory()
        try FileManager.default.createDirectory(at: source, withIntermediateDirectories: false)
        let schema = Schema(versionedSchema: AlienAtomicSchema.self)
        let config = ModelConfiguration("AlienAtomic", schema: schema,
                                        url: source.appendingPathComponent("Alien.sqlite"),
                                        cloudKitDatabase: .none)
        let alien = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(alien)
        context.insert(AlienAtomicSchema.Alien(value: "synthetic"))
        try context.save()
        let destination = try fixtureDirectory()
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: false)
        try Data("synthetic-atomic:1.0.0\n".utf8).write(to: destination.appendingPathComponent("fixture.version"))
        var before: [String: Data] = [:]
        for suffix in ["", "-wal", "-shm"] {
            let input = source.appendingPathComponent("Alien.sqlite" + suffix)
            guard FileManager.default.fileExists(atPath: input.path) else { continue }
            let name = "AtomicFixture.sqlite" + suffix
            let output = destination.appendingPathComponent(name)
            try FileManager.default.copyItem(at: input, to: output)
            before[name] = try Data(contentsOf: output)
        }
        XCTAssertNotNil(before["AtomicFixture.sqlite"])
        XCTAssertThrowsError(try SyntheticAtomicCommandStore(syntheticDirectory: destination)) { error in
            XCTAssertEqual(error as? SyntheticTransactionError, .invalidFixture)
        }
        for (name, bytes) in before {
            XCTAssertEqual(try Data(contentsOf: destination.appendingPathComponent(name)), bytes, name)
        }
        withExtendedLifetime((alien, context)) {}
    }

    func testSecondActorAndOutOfTempPathFailClosed() throws {
        let directory = try fixtureDirectory()
        let first = try SyntheticAtomicCommandStore(syntheticDirectory: directory)
        XCTAssertThrowsError(try SyntheticAtomicCommandStore(syntheticDirectory: directory)) { error in
            XCTAssertEqual(error as? SyntheticTransactionError, .busy)
        }
        XCTAssertThrowsError(try SyntheticAtomicCommandStore(syntheticDirectory: URL(fileURLWithPath: "/"))) { error in
            XCTAssertEqual(error as? SyntheticTransactionError, .invalidFixture)
        }
        withExtendedLifetime(first) {}
    }
}
#endif
