import DomainTypes
import Foundation
import SwiftData
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
@Model final class IndependentV2Alien { var text: String; init(_ text: String) { self.text = text } }
private enum IndependentV2AlienSchema: VersionedSchema {
    static let versionIdentifier = Schema.Version(2, 0, 0)
    static var models: [any PersistentModel.Type] { [IndependentV2Alien.self] }
}

@MainActor final class IndependentPrivateReceiptsTests: XCTestCase {
    private enum Outcome: Sendable { case applied, replayed, conflict, other }
    private let fm = FileManager.default
    private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
    private func identity(_ w: Int = 1, _ d: Int = 2) -> GuestWorkspaceIdentity {
        GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: uuid(w))!, deviceID: DeviceID(rawValue: uuid(d))!)
    }
    private func rid(_ n: Int = 3) -> RecordID { RecordID(rawValue: uuid(n))! }
    private func command(_ n: Int, w: Int = 1, d: Int = 2, record: Int = 3,
                         millis: Int64 = 1_723_456_789_012, scope: LocalDeliveryScope = .localOnly,
                         payload: Data = Data("synthetic".utf8)) -> GuestLocalMutation {
        GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: WorkspaceID(rawValue: uuid(w))!,
            commandID: CommandID(rawValue: uuid(n))!, deviceID: DeviceID(rawValue: uuid(d))!,
            occurredAt: Instant(millisecondsSince1970: millis)!, deliveryScope: scope), recordID: rid(record), payload: payload)
    }
    private func parent() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_PRIVATE_RECEIPTS_INDEPENDENT_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? fm.temporaryDirectory
        let folder = root.appendingPathComponent("independent-private-receipts-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: false)
        return folder
    }
    private func repository(_ w: Int = 1, _ d: Int = 2) throws -> GuestLocalRepository {
        let root = try parent().appendingPathComponent("store", isDirectory: true)
        return try GuestLocalRepository(syntheticDirectory: root, identity: identity(w, d), mode: .createFresh, protectionCheck: { _ in })
    }
    private func exclude(_ item: URL) throws {
        var url = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        try url.setResourceValues(values)
    }
    private func detachedStore() throws -> URL {
        let root = try parent().appendingPathComponent("store", isDirectory: true)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        try exclude(root)
        let marker = "guest-local-repository:2\nworkspace:\(identity().workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity().deviceID.rawValue.uuidString.lowercased())\n"
        for (name, bytes) in [(".guest-repository.lock", Data()), ("repository.version", Data(marker.utf8))] {
            let file = root.appendingPathComponent(name); try bytes.write(to: file); try exclude(file)
        }
        return root
    }
    private func bytes(_ root: URL) throws -> [String: Data] {
        try Dictionary(uniqueKeysWithValues: fm.contentsOfDirectory(atPath: root.path).map { ($0, try Data(contentsOf: root.appendingPathComponent($0))) })
    }

    func testReplayAfterEditReturnsOnlyOpaqueReceiptAndCurrentReadIsSeparate() async throws {
        let repo = try repository()
        let first = command(11, millis: 1_723_456_789_012, payload: Data("historical-private-sentinel-a".utf8))
        let applied = try await repo.apply(first)
        XCTAssertEqual(applied.status, .applied)
        XCTAssertEqual(applied.commandID, first.metadata.commandID)
        XCTAssertEqual(applied.recordID, first.recordID)
        XCTAssertEqual(applied.workspaceID, identity().workspaceID)
        XCTAssertEqual(applied.revision, 1)
        let edit = try await repo.apply(command(12, millis: 1_723_456_789_099, payload: Data("current-private-sentinel-b".utf8)))
        XCTAssertEqual(edit.revision, 2)
        let replay = try await repo.apply(first)
        XCTAssertEqual(replay.status, .alreadyApplied)
        XCTAssertEqual(replay.revision, 1)
        XCTAssertEqual(replay.recordID, applied.recordID)
        let fields = Mirror(reflecting: replay).children
        XCTAssertEqual(Set(fields.compactMap(\.label)), ["workspaceID", "commandID", "recordID", "revision", "status"])
        XCTAssertFalse(fields.contains { $0.value is Data || $0.value is Instant })
        let current = try await repo.read(rid())
        XCTAssertEqual(current?.revision, 2)
        XCTAssertEqual(current?.payload, Data("current-private-sentinel-b".utf8))
        XCTAssertEqual(current?.updatedAt.millisecondsSince1970, 1_723_456_789_099)
    }

    func testConflictsScopesAndWorkspaceDoNotMutateCurrentRecord() async throws {
        let repo = try repository()
        let first = command(21, payload: Data("old-synthetic".utf8))
        _ = try await repo.apply(first)
        let variants = [command(21, record: 4, payload: Data("old-synthetic".utf8)),
                        command(21, millis: 1_723_456_789_013, payload: Data("old-synthetic".utf8)),
                        command(21, payload: Data("changed-synthetic".utf8))]
        for variant in variants {
            do { _ = try await repo.apply(variant); XCTFail("conflict accepted") }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .conflictingCommand) }
        }
        for scope in LocalDeliveryScope.allCases where scope != .localOnly {
            do { _ = try await repo.apply(command(22, scope: scope)); XCTFail("remote scope accepted") }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .unsupportedScope) }
        }
        do { _ = try await repo.apply(command(22, w: 5)); XCTFail("foreign workspace accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        do { _ = try await repo.apply(command(22, d: 6)); XCTFail("foreign device accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        let current = try await repo.read(rid())
        XCTAssertEqual(current?.payload, Data("old-synthetic".utf8))
        XCTAssertEqual(current?.revision, 1)
        let accepted = try await repo.apply(command(22, payload: Data("local".utf8)))
        XCTAssertEqual(accepted.status, .applied)
        XCTAssertEqual(accepted.revision, 2)
    }

    func testRevisionsAndReceiptRollbackRemainAtomicAcrossRecords() async throws {
        let repo = try repository()
        let a = try await repo.apply(command(31, record: 3))
        let b = try await repo.apply(command(32, record: 4))
        let edit = try await repo.apply(command(33, record: 3, payload: Data("edit".utf8)))
        XCTAssertEqual([a.revision, b.revision, edit.revision], [1, 2, 3])
        for stage in [GuestRepositoryFailure.afterRecord, .afterReceipt, .beforeSave] {
            do { _ = try await repo.apply(command(34, record: 5), injecting: stage); XCTFail("failure not injected") }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
            let absent = try await repo.read(rid(5)); XCTAssertNil(absent)
        }
        let fourth = try await repo.apply(command(34, record: 5))
        XCTAssertEqual(fourth.revision, 4)
        XCTAssertEqual(fourth.status, .applied)
        let replay = try await repo.apply(command(31, record: 3))
        XCTAssertEqual(replay.revision, 1)
        XCTAssertEqual(replay.status, .alreadyApplied)
    }

    func testSameCommandAndRecordIDsAreIsolatedAcrossWorkspaceStores() async throws {
        let a = try repository(1, 2), b = try repository(5, 6)
        let resultA = try await a.apply(command(41, w: 1, d: 2, payload: Data("A".utf8)))
        let resultB = try await b.apply(command(41, w: 5, d: 6, payload: Data("B".utf8)))
        XCTAssertEqual(resultA.revision, 1); XCTAssertEqual(resultB.revision, 1)
        XCTAssertEqual(resultA.workspaceID, identity(1, 2).workspaceID)
        XCTAssertEqual(resultB.workspaceID, identity(5, 6).workspaceID)
        let readA = try await a.read(rid()), readB = try await b.read(rid())
        XCTAssertEqual(readA?.payload, Data("A".utf8)); XCTAssertEqual(readB?.payload, Data("B".utf8))
    }

    func testConcurrentIdenticalAndConflictingCommandsHaveOneWinner() async throws {
        let repo = try repository()
        let original = command(51, payload: Data("same".utf8))
        let results = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for _ in 0..<12 { group.addTask {
                do { return try await repo.apply(original).status == .applied ? .applied : .replayed }
                catch { return .other }
            } }
            var list: [Outcome] = []; for await item in group { list.append(item) }; return list
        }
        XCTAssertEqual(results.filter { if case .applied = $0 { true } else { false } }.count, 1)
        XCTAssertEqual(results.filter { if case .replayed = $0 { true } else { false } }.count, 11)
        let options = (0..<8).map { command(52, payload: Data("different-\($0)".utf8)) }
        let conflicting = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for option in options { group.addTask {
                do { _ = try await repo.apply(option); return .applied }
                catch GuestRepositoryError.conflictingCommand { return .conflict }
                catch { return .other }
            } }
            var list: [Outcome] = []; for await item in group { list.append(item) }; return list
        }
        XCTAssertEqual(conflicting.filter { if case .applied = $0 { true } else { false } }.count, 1)
        XCTAssertEqual(conflicting.filter { if case .conflict = $0 { true } else { false } }.count, 7)
        let current = try await repo.read(rid()); XCTAssertEqual(current?.revision, 2)
    }

    func testAlienSchemaWithMatchingV2MarkerAndWALRemainsUnchanged() throws {
        let root = try detachedStore()
        let alien = root.deletingLastPathComponent().appendingPathComponent("alien", isDirectory: true)
        try fm.createDirectory(at: alien, withIntermediateDirectories: false)
        let source = alien.appendingPathComponent("GuestRepository.sqlite")
        let schema = Schema(versionedSchema: IndependentV2AlienSchema.self)
        let config = ModelConfiguration("GuestLocalRepository", schema: schema, url: source, allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container); context.autosaveEnabled = false
        context.insert(IndependentV2Alien("synthetic-alien")); try context.save()
        let names = try fm.contentsOfDirectory(atPath: alien.path)
        XCTAssertTrue(names.contains("GuestRepository.sqlite-wal"))
        for name in names where name.hasPrefix("GuestRepository.sqlite") {
            let item = root.appendingPathComponent(name); try fm.copyItem(at: alien.appendingPathComponent(name), to: item); try exclude(item)
        }
        let before = try bytes(root)
        XCTAssertThrowsError(try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .openExisting, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? GuestRepositoryError, .unsupportedVersion)
        }
        XCTAssertEqual(try bytes(root), before)
        withExtendedLifetime((container, context)) {}
    }

    func testPostSaveIndeterminateRechecksCurrentSidecars() async throws {
        let container = try parent(), root = container.appendingPathComponent("store", isDirectory: true), audit = container.appendingPathComponent("checks")
        try Data().write(to: audit)
        let repo = try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .createFresh, protectionCheck: { item in
            let handle = try FileHandle(forWritingTo: audit); defer { try? handle.close() }
            try handle.seekToEnd(); try handle.write(contentsOf: Data((item.lastPathComponent + "\n").utf8))
        })
        let before = Set(try fm.contentsOfDirectory(atPath: root.path)); try Data().write(to: audit)
        do { _ = try await repo.apply(command(71), injecting: .afterSave); XCTFail("expected indeterminate") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        let after = Set(try fm.contentsOfDirectory(atPath: root.path))
        let checked = try String(contentsOf: audit, encoding: .utf8).split(separator: "\n").map(String.init)
        for name in after where name.hasPrefix("GuestRepository.sqlite") {
            XCTAssertGreaterThanOrEqual(checked.filter { $0 == name }.count, before.contains(name) ? 2 : 1)
            XCTAssertEqual(try URL(fileURLWithPath: root.appendingPathComponent(name).path).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
        do { _ = try await repo.read(rid()); XCTFail("indeterminate actor reused") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }

    func testPlatformVerifierDoesNotInventProtection() throws {
        #if targetEnvironment(simulator)
        let root = try parent().appendingPathComponent("store", isDirectory: true)
        do {
            _ = try GuestLocalRepository(syntheticDirectoryWithPlatformVerifier: root, identity: identity(), mode: .createFresh)
            XCTAssertEqual(try fm.attributesOfItem(atPath: root.path)[.protectionKey] as? FileProtectionType, .complete)
        } catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        #else
        throw XCTSkip("Simulator metadata check only.")
        #endif
    }
}
#endif
