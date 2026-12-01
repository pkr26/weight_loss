import DomainTypes
import Foundation
import SwiftData
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
@Model
final class IndependentAtomicAlien {
    var content: String
    init(content: String) { self.content = content }
}

@MainActor
final class IndependentAtomicCommandTests: XCTestCase {
    private enum Outcome: Equatable, Sendable { case applied, replayed, conflict, other }

    private func uuid(_ number: Int) -> UUID {
        UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(number)))!
    }

    private func workspace(_ number: Int) -> WorkspaceID { WorkspaceID(rawValue: uuid(number))! }
    private func record(_ number: Int) -> RecordID { RecordID(rawValue: uuid(number))! }

    private func testRoot() -> URL {
        ProcessInfo.processInfo.environment["WL_ATOMIC_INDEPENDENT_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? FileManager.default.temporaryDirectory
    }

    private func mutation(command: Int, workspace: Int = 1, device: Int = 2,
                          millis: Int64 = 1_700_000_000_000, record: Int = 3,
                          value: Int64, scope: LocalDeliveryScope) -> SyntheticMutation {
        let metadata = LocalCommandMetadata(workspaceID: self.workspace(workspace),
                                            commandID: CommandID(rawValue: uuid(command))!,
                                            deviceID: DeviceID(rawValue: uuid(device))!,
                                            occurredAt: Instant(millisecondsSince1970: millis)!,
                                            deliveryScope: scope)
        return SyntheticMutation(metadata: metadata, recordID: self.record(record), value: value)
    }

    private func store() throws -> SyntheticAtomicCommandStore {
        let parent = testRoot().appendingPathComponent("independent-atomic-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        // Test-owned stores remain until the entire process has exited.
        return try SyntheticAtomicCommandStore(syntheticDirectory: parent.appendingPathComponent("fixture", isDirectory: true))
    }

    private func assertState(_ store: SyntheticAtomicCommandStore, workspace: Int = 1, record: Int = 3,
                             value: Int64?, receipts: Int, outbox: Int,
                             file: StaticString = #filePath, line: UInt = #line) async throws {
        let result = try await store.snapshot(workspaceID: self.workspace(workspace), recordID: self.record(record))
        XCTAssertEqual(result.value, value, file: file, line: line)
        XCTAssertEqual(result.receiptCount, receipts, file: file, line: line)
        XCTAssertEqual(result.outboxCount, outbox, file: file, line: line)
    }

    func testSixScopesAndWorkspaceIsolation() async throws {
        let store = try store()
        var expectedOutbox = 0
        for (index, scope) in LocalDeliveryScope.allCases.enumerated() {
            let id = 100 + index
            let value = Int64(10 + index)
            let result = try await store.commit(mutation(command: id, record: id, value: value, scope: scope))
            XCTAssertEqual(result, .applied)
            if scope != .localOnly { expectedOutbox += 1 }
            try await assertState(store, record: id, value: value, receipts: index + 1, outbox: expectedOutbox)
        }
        try await assertState(store, workspace: 999, record: 100, value: nil, receipts: 0, outbox: 0)
    }

    func testPreSaveFailuresRollbackExistingRecordAndLeaveNoPendingWrites() async throws {
        let store = try store()
        let initial = mutation(command: 1, value: 10, scope: .localOnly)
        let initialResult = try await store.commit(initial)
        XCTAssertEqual(initialResult, .applied)
        let stages: [(SyntheticFailurePoint, SyntheticTransactionError)] = [
            (.afterRecord, .injectedFailure), (.afterReceipt, .injectedFailure),
            (.afterOutbox, .injectedFailure), (.beforeSave, .injectedFailure),
            (.simulatedSaveFailure, .indeterminate)
        ]
        for (index, (stage, expected)) in stages.enumerated() {
            do {
                _ = try await store.commit(mutation(command: 10 + index, value: Int64(900 + index), scope: .appSync),
                                           injecting: stage)
                XCTFail("injected transaction stage must fail")
            } catch { XCTAssertEqual(error as? SyntheticTransactionError, expected) }
            try await assertState(store, value: 10, receipts: 1, outbox: 0)
        }
        let result = try await store.commit(mutation(command: 99, value: 20, scope: .appSync))
        XCTAssertEqual(result, .applied)
        try await assertState(store, value: 20, receipts: 2, outbox: 1)
    }

    func testPreSaveFailureOnNewRecordLeavesNoReceiptOrOutbox() async throws {
        let store = try store()
        do {
            _ = try await store.commit(mutation(command: 19, value: 77, scope: .medicationSync), injecting: .afterOutbox)
            XCTFail("expected injected failure")
        } catch { XCTAssertEqual(error as? SyntheticTransactionError, .injectedFailure) }
        try await assertState(store, value: nil, receipts: 0, outbox: 0)
        let result = try await store.commit(mutation(command: 20, value: 88, scope: .localOnly))
        XCTAssertEqual(result, .applied)
        try await assertState(store, value: 88, receipts: 1, outbox: 0)
    }

    func testPostSaveErrorIsIndeterminateThenIdenticalRetryReplays() async throws {
        let store = try store()
        let command = mutation(command: 30, value: 31, scope: .appSync)
        do { _ = try await store.commit(command, injecting: .afterSave); XCTFail("expected indeterminate result") }
        catch { XCTAssertEqual(error as? SyntheticTransactionError, .indeterminate) }
        try await assertState(store, value: 31, receipts: 1, outbox: 1)
        let retry = try await store.commit(command)
        XCTAssertEqual(retry, .replayed)
        try await assertState(store, value: 31, receipts: 1, outbox: 1)
    }

    func testSameCommandIDWithAnyChangedFieldConflictsWithoutLeak() async throws {
        let store = try store()
        let base = mutation(command: 42, value: 884_455_667, scope: .localOnly)
        _ = try await store.commit(base)
        let changed: [SyntheticMutation] = [
            mutation(command: 42, workspace: 8, value: 884_455_667, scope: .localOnly),
            mutation(command: 42, device: 9, value: 884_455_667, scope: .localOnly),
            mutation(command: 42, millis: 1_700_000_000_001, value: 884_455_667, scope: .localOnly),
            mutation(command: 42, record: 11, value: 884_455_667, scope: .localOnly),
            mutation(command: 42, value: 884_455_668, scope: .localOnly),
            mutation(command: 42, value: 884_455_667, scope: .appSync)
        ]
        for candidate in changed {
            do { _ = try await store.commit(candidate); XCTFail("changed reuse must conflict") }
            catch {
                XCTAssertEqual(error as? SyntheticTransactionError, .conflictingCommand)
                XCTAssertFalse(String(reflecting: error).contains("884455667"))
                XCTAssertFalse(String(reflecting: error).contains(uuid(42).uuidString))
            }
        }
        try await assertState(store, value: 884_455_667, receipts: 1, outbox: 0)
        try await assertState(store, workspace: 8, value: nil, receipts: 0, outbox: 0)
    }

    func testConcurrentIdenticalRequestsApplyOnceAndReplay() async throws {
        let store = try store()
        let command = mutation(command: 51, value: 51, scope: .appSync)
        let results = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for _ in 0..<10 {
                group.addTask {
                    do {
                        return try await store.commit(command) == .applied ? .applied : .replayed
                    } catch { return .other }
                }
            }
            var collected: [Outcome] = []
            for await value in group { collected.append(value) }
            return collected
        }
        XCTAssertEqual(results.filter { $0 == .applied }.count, 1)
        XCTAssertEqual(results.filter { $0 == .replayed }.count, 9)
        try await assertState(store, value: 51, receipts: 1, outbox: 1)
    }

    func testConcurrentConflictingReuseCommitsExactlyOneVersion() async throws {
        let store = try store()
        let commands = [mutation(command: 61, value: 61, scope: .appSync),
                        mutation(command: 61, value: 62, scope: .appSync)]
        let results = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for command in commands {
                group.addTask {
                    do { return try await store.commit(command) == .applied ? .applied : .replayed }
                    catch SyntheticTransactionError.conflictingCommand { return .conflict }
                    catch { return .other }
                }
            }
            var collected: [Outcome] = []
            for await value in group { collected.append(value) }
            return collected
        }
        XCTAssertEqual(results.filter { $0 == .applied }.count, 1)
        XCTAssertEqual(results.filter { $0 == .conflict }.count, 1)
        let snapshot = try await store.snapshot(workspaceID: workspace(1), recordID: record(3))
        XCTAssertTrue(snapshot.value == 61 || snapshot.value == 62)
        XCTAssertEqual(snapshot.receiptCount, 1)
        XCTAssertEqual(snapshot.outboxCount, 1)
    }

    func testConcurrentDistinctCommandsRetainEveryRecordAndReceipt() async throws {
        let store = try store()
        let commands = (0..<20).map { mutation(command: 200 + $0, record: 400 + $0,
                                               value: Int64($0), scope: $0.isMultiple(of: 2) ? .localOnly : .appSync) }
        let outcomes = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for command in commands {
                group.addTask {
                    do { return try await store.commit(command) == .applied ? .applied : .replayed }
                    catch { return .other }
                }
            }
            var collected: [Outcome] = []
            for await value in group { collected.append(value) }
            return collected
        }
        XCTAssertEqual(outcomes.filter { $0 == .applied }.count, 20)
        for index in 0..<20 {
            try await assertState(store, record: 400 + index, value: Int64(index), receipts: 20, outbox: 10)
        }
    }

    func testAlienSwiftDataSchemaWithValidMarkerAndLiveWALIsNeverRewritten() throws {
        let parent = testRoot().appendingPathComponent("independent-atomic-alien-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        try Data("synthetic-atomic:1.0.0\n".utf8).write(to: directory.appendingPathComponent("fixture.version"))
        let schema = Schema([IndependentAtomicAlien.self])
        let config = ModelConfiguration("AtomicAlien", schema: schema, url: directory.appendingPathComponent("AtomicFixture.sqlite"),
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.autosaveEnabled = false
        context.insert(IndependentAtomicAlien(content: "synthetic-alien"))
        try context.save()
        let files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        XCTAssertTrue(files.contains { $0.lastPathComponent == "AtomicFixture.sqlite-wal" }, "fixture must include a live WAL")
        let before = try Dictionary(uniqueKeysWithValues: files.map { ($0.lastPathComponent, try Data(contentsOf: $0)) })
        XCTAssertThrowsError(try SyntheticAtomicCommandStore(syntheticDirectory: directory),
                             "an alien model must not be auto-migrated")
        for file in files { XCTAssertEqual(try Data(contentsOf: file), before[file.lastPathComponent], file.lastPathComponent) }
        withExtendedLifetime((container, context)) {}
    }

    func testCorruptStoreAndSidecarsAreNeverDeletedOrRewritten() throws {
        let parent = testRoot().appendingPathComponent("independent-atomic-corrupt-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        try Data("synthetic-atomic:1.0.0\n".utf8).write(to: directory.appendingPathComponent("fixture.version"))
        let files: [(String, Data)] = [("AtomicFixture.sqlite", Data("corrupt-synthetic-db".utf8)),
                                      ("AtomicFixture.sqlite-wal", Data("synthetic-wal".utf8)),
                                      ("AtomicFixture.sqlite-shm", Data("synthetic-shm".utf8))]
        for (name, value) in files { try value.write(to: directory.appendingPathComponent(name)) }
        XCTAssertThrowsError(try SyntheticAtomicCommandStore(syntheticDirectory: directory))
        for (name, value) in files { XCTAssertEqual(try Data(contentsOf: directory.appendingPathComponent(name)), value) }
    }
}
#endif
