import DomainTypes
import Foundation
import SwiftData
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
@Model
final class IndependentGuestAlienModel {
    var content: String
    init(content: String) { self.content = content }
}

private enum IndependentGuestAlienSchema: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [IndependentGuestAlienModel.self] }
}

@MainActor
final class IndependentGuestRepositoryTests: XCTestCase {
    private enum ConcurrentOutcome: Sendable { case applied, replayed, conflict, other }
    private struct ProtectionDenied: Error {}
    private let fm = FileManager.default

    private func uuid(_ n: Int) -> UUID {
        UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))!
    }
    private func identity(_ w: Int = 1, _ d: Int = 2) -> GuestWorkspaceIdentity {
        GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: uuid(w))!, deviceID: DeviceID(rawValue: uuid(d))!)
    }
    private func recordID(_ n: Int = 3) -> RecordID { RecordID(rawValue: uuid(n))! }
    private func mutation(_ n: Int, w: Int = 1, d: Int = 2, record: Int = 3,
                          millis: Int64 = 1_700_000_000_000, scope: LocalDeliveryScope = .localOnly,
                          payload: Data = Data("synthetic".utf8)) -> GuestLocalMutation {
        let metadata = LocalCommandMetadata(workspaceID: WorkspaceID(rawValue: uuid(w))!,
                                            commandID: CommandID(rawValue: uuid(n))!,
                                            deviceID: DeviceID(rawValue: uuid(d))!,
                                            occurredAt: Instant(millisecondsSince1970: millis)!,
                                            deliveryScope: scope)
        return GuestLocalMutation(metadata: metadata, recordID: recordID(record), payload: payload)
    }
    private func parent() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_GUEST_REPO_INDEPENDENT_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? fm.temporaryDirectory
        let folder = root.appendingPathComponent("independent-guest-repo-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: false)
        return folder
    }
    private func repository(_ w: Int = 1, _ d: Int = 2) throws -> GuestLocalRepository {
        let dir = try parent().appendingPathComponent("store", isDirectory: true)
        return try GuestLocalRepository(syntheticDirectory: dir, identity: identity(w, d), mode: .createFresh, protectionCheck: { _ in })
    }
    private func exclude(_ item: URL) throws {
        var fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try fresh.setResourceValues(values)
    }
    private func detachedStore() throws -> URL {
        let root = try parent().appendingPathComponent("store", isDirectory: true)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        try exclude(root)
        let marker = "guest-local-repository:1\nworkspace:\(identity().workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity().deviceID.rawValue.uuidString.lowercased())\n"
        for (name, bytes) in [(".guest-repository.lock", Data()), ("repository.version", Data(marker.utf8))] {
            let file = root.appendingPathComponent(name)
            try bytes.write(to: file)
            try exclude(file)
        }
        return root
    }
    private func storeBytes(_ root: URL) throws -> [String: Data] {
        let names = try fm.contentsOfDirectory(atPath: root.path)
        return try Dictionary(uniqueKeysWithValues: names.map { ($0, try Data(contentsOf: root.appendingPathComponent($0))) })
    }

    func testReplayReturnsOriginalResultAfterLaterMutation() async throws {
        let repo = try repository()
        let first = mutation(11, millis: 1_700_000_000_001, payload: Data("first".utf8))
        let result = try await repo.apply(first)
        XCTAssertFalse(result.replayed)
        XCTAssertEqual(result.record.revision, 1)
        XCTAssertEqual(result.record.schemaVersion, 1)
        let second = try await repo.apply(mutation(12, millis: 1_700_000_000_002, payload: Data("second".utf8)))
        XCTAssertEqual(second.record.revision, 2)
        let replay = try await repo.apply(first)
        XCTAssertTrue(replay.replayed)
        XCTAssertEqual(replay.record, result.record)
        let current = try await repo.read(recordID())
        XCTAssertEqual(current, second.record)
    }

    func testWorkspaceRevisionIsGlobalAndRollbackDoesNotAdvanceIt() async throws {
        let repo = try repository()
        let first = mutation(101, record: 3, payload: Data("a1".utf8))
        let a1 = try await repo.apply(first)
        let b2 = try await repo.apply(mutation(102, record: 4, payload: Data("b2".utf8)))
        let a3 = try await repo.apply(mutation(103, record: 3, payload: Data("a3".utf8)))
        XCTAssertEqual([a1.record.revision, b2.record.revision, a3.record.revision], [1, 2, 3])
        do { _ = try await repo.apply(mutation(104, record: 5), injecting: .afterReceipt); XCTFail("missing injected failure") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        do { _ = try await repo.apply(mutation(101, record: 5)); XCTFail("conflicting ID accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .conflictingCommand) }
        let replay = try await repo.apply(first)
        XCTAssertTrue(replay.replayed)
        XCTAssertEqual(replay.record, a1.record)
        let c4 = try await repo.apply(mutation(104, record: 5, payload: Data("c4".utf8)))
        XCTAssertEqual(c4.record.revision, 4)
        let a = try await repo.read(recordID(3))
        let b = try await repo.read(recordID(4))
        XCTAssertEqual(a, a3.record)
        XCTAssertEqual(b, b2.record)
    }

    func testSeparateWorkspacesWithSameRecordAndCommandIDsStayIsolated() async throws {
        let a = try repository(1, 2)
        let b = try repository(5, 6)
        let ar = try await a.apply(mutation(21, w: 1, d: 2, payload: Data("workspace-a".utf8)))
        let br = try await b.apply(mutation(21, w: 5, d: 6, payload: Data("workspace-b".utf8)))
        XCTAssertEqual(ar.record.workspaceID, identity(1, 2).workspaceID)
        XCTAssertEqual(br.record.workspaceID, identity(5, 6).workspaceID)
        let firstA = try await a.read(recordID())
        let firstB = try await b.read(recordID())
        XCTAssertEqual(firstA, ar.record)
        XCTAssertEqual(firstB, br.record)
        do { _ = try await a.apply(mutation(22, w: 5, d: 2)); XCTFail("foreign workspace accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        do { _ = try await a.apply(mutation(22, w: 1, d: 6)); XCTFail("foreign device accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        let afterA = try await a.read(recordID())
        let afterB = try await b.read(recordID())
        XCTAssertEqual(afterA, ar.record)
        XCTAssertEqual(afterB, br.record)
    }

    func testConflictAndRemoteScopesDoNotChangeRecord() async throws {
        let repo = try repository()
        let original = mutation(30, payload: Data("ORIGINAL_SYNTHETIC".utf8))
        let saved = try await repo.apply(original)
        let conflicts = [mutation(30, record: 4, payload: Data("ORIGINAL_SYNTHETIC".utf8)),
                         mutation(30, millis: 1_700_000_000_001, payload: Data("ORIGINAL_SYNTHETIC".utf8)),
                         mutation(30, payload: Data("DIFFERENT_SYNTHETIC".utf8))]
        for command in conflicts {
            do { _ = try await repo.apply(command); XCTFail("conflicting replay accepted") }
            catch {
                XCTAssertEqual(error as? GuestRepositoryError, .conflictingCommand)
                XCTAssertFalse(String(reflecting: error).contains("SYNTHETIC"))
            }
        }
        for scope in LocalDeliveryScope.allCases where scope != .localOnly {
            do { _ = try await repo.apply(mutation(31, scope: scope)); XCTFail("remote scope accepted") }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .unsupportedScope) }
        }
        let after = try await repo.read(recordID())
        let absent = try await repo.read(recordID(4))
        XCTAssertEqual(after, saved.record)
        XCTAssertNil(absent)
        let valid = try await repo.apply(mutation(31, payload: Data("local".utf8)))
        XCTAssertFalse(valid.replayed)
        XCTAssertEqual(valid.record.revision, 2)
    }

    func testPayloadBoundaryAndPreSaveRollback() async throws {
        let repo = try repository()
        let accepted = try await repo.apply(mutation(40, payload: Data(repeating: 0x11, count: 4096)))
        do { _ = try await repo.apply(mutation(41, payload: Data(repeating: 0x22, count: 4097))); XCTFail("oversized payload accepted") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .invalidPayload) }
        for stage in [GuestRepositoryFailure.afterRecord, .afterReceipt, .beforeSave] {
            do { _ = try await repo.apply(mutation(41, payload: Data("candidate".utf8)), injecting: stage); XCTFail("missing failure") }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
            let after = try await repo.read(recordID())
            XCTAssertEqual(after, accepted.record)
        }
        let committed = try await repo.apply(mutation(41, payload: Data("candidate".utf8)))
        XCTAssertFalse(committed.replayed)
        XCTAssertEqual(committed.record.revision, 2)
    }

    func testConcurrentIdenticalAndConflictingCommandsAreSerialized() async throws {
        let repo = try repository()
        let shared = mutation(51, payload: Data("same".utf8))
        let outcomes = await withTaskGroup(of: ConcurrentOutcome.self, returning: [ConcurrentOutcome].self) { group in
            for _ in 0..<12 {
                group.addTask {
                    do { let result = try await repo.apply(shared); return result.replayed ? .replayed : .applied }
                    catch { return .other }
                }
            }
            var values: [ConcurrentOutcome] = []
            for await item in group { values.append(item) }
            return values
        }
        XCTAssertEqual(outcomes.filter { if case .applied = $0 { true } else { false } }.count, 1)
        XCTAssertEqual(outcomes.filter { if case .replayed = $0 { true } else { false } }.count, 11)
        let candidates = (0..<10).map { mutation(52, payload: Data("candidate-\($0)".utf8)) }
        let changed = await withTaskGroup(of: ConcurrentOutcome.self, returning: [ConcurrentOutcome].self) { group in
            for candidate in candidates {
                group.addTask {
                    do { _ = try await repo.apply(candidate); return .applied }
                    catch GuestRepositoryError.conflictingCommand { return .conflict }
                    catch { return .other }
                }
            }
            var values: [ConcurrentOutcome] = []
            for await item in group { values.append(item) }
            return values
        }
        XCTAssertEqual(changed.filter { if case .applied = $0 { true } else { false } }.count, 1)
        XCTAssertEqual(changed.filter { if case .conflict = $0 { true } else { false } }.count, 9)
        let current = try await repo.read(recordID())
        XCTAssertEqual(current?.revision, 2)
    }

    func testVerifierFailureInvalidatesRepository() async throws {
        let container = try parent()
        let trigger = container.appendingPathComponent("deny")
        let directory = container.appendingPathComponent("store", isDirectory: true)
        let repo = try GuestLocalRepository(syntheticDirectory: directory, identity: identity(), mode: .createFresh, protectionCheck: { _ in
            if FileManager.default.fileExists(atPath: trigger.path) { throw ProtectionDenied() }
        })
        _ = try await repo.apply(mutation(61))
        try Data().write(to: trigger)
        do { _ = try await repo.read(recordID()); XCTFail("unverified store opened") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        try fm.removeItem(at: trigger)
        do { _ = try await repo.read(recordID()); XCTFail("invalidated actor reused") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }

    func testActuallyClearedRootExclusionInvalidatesRepository() async throws {
        let directory = try parent().appendingPathComponent("store", isDirectory: true)
        let repo = try GuestLocalRepository(syntheticDirectory: directory, identity: identity(), mode: .createFresh, protectionCheck: { _ in })
        _ = try await repo.apply(mutation(71))
        _ = try directory.resourceValues(forKeys: [.isExcludedFromBackupKey])
        var fresh = URL(fileURLWithPath: directory.path, isDirectory: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = false
        try fresh.setResourceValues(values)
        let observed = try URL(fileURLWithPath: directory.path, isDirectory: true).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        XCTAssertEqual(observed, false)
        do { _ = try await repo.read(recordID()); XCTFail("repository ignored lost exclusion") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        try exclude(directory)
        do { _ = try await repo.apply(mutation(72)); XCTFail("invalidated repository reused") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }

    func testPostSaveErrorRechecksEveryCurrentFileAndSidecar() async throws {
        let container = try parent()
        let audit = container.appendingPathComponent("synthetic-protection-checks")
        let directory = container.appendingPathComponent("store", isDirectory: true)
        try Data().write(to: audit)
        let repo = try GuestLocalRepository(syntheticDirectory: directory, identity: identity(), mode: .createFresh, protectionCheck: { item in
            let handle = try FileHandle(forWritingTo: audit)
            defer { try? handle.close() }
            try handle.seekToEnd()
            try handle.write(contentsOf: Data((item.lastPathComponent + "\n").utf8))
        })
        let before = Set(try fm.contentsOfDirectory(atPath: directory.path))
        try Data().write(to: audit)
        do { _ = try await repo.apply(mutation(81), injecting: .afterSave); XCTFail("expected indeterminate") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        let after = Set(try fm.contentsOfDirectory(atPath: directory.path))
        let entries = try String(contentsOf: audit, encoding: .utf8).split(separator: "\n").map(String.init)
        for name in after {
            if name.hasPrefix("GuestRepository.sqlite") {
                let expectedChecks = before.contains(name) ? 2 : 1
                XCTAssertGreaterThanOrEqual(entries.filter { $0 == name }.count, expectedChecks, "missing verification of \(name) after the save error")
            }
            let fresh = URL(fileURLWithPath: directory.appendingPathComponent(name).path)
            XCTAssertEqual(try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
        do { _ = try await repo.read(recordID()); XCTFail("indeterminate actor reused") }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }

    func testSimulatorPlatformProtectionIsNotInvented() throws {
        #if targetEnvironment(simulator)
        let directory = try parent().appendingPathComponent("store", isDirectory: true)
        do {
            _ = try GuestLocalRepository(syntheticDirectoryWithPlatformVerifier: directory, identity: identity(), mode: .createFresh)
            let attrs = try fm.attributesOfItem(atPath: directory.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
        } catch {
            XCTAssertEqual(error as? GuestRepositoryError, .unavailable)
            XCTAssertFalse(fm.fileExists(atPath: directory.appendingPathComponent("GuestRepository.sqlite").path))
        }
        #else
        throw XCTSkip("This observes simulator metadata, not physical protection.")
        #endif
    }

    func testMatchingMarkerCannotAutoMigrateAlienSchemaOrChangeLiveWALCopy() throws {
        let root = try detachedStore()
        let alienRoot = root.deletingLastPathComponent().appendingPathComponent("alien", isDirectory: true)
        try fm.createDirectory(at: alienRoot, withIntermediateDirectories: false)
        let source = alienRoot.appendingPathComponent("GuestRepository.sqlite")
        let schema = Schema(versionedSchema: IndependentGuestAlienSchema.self)
        let config = ModelConfiguration("GuestLocalRepository", schema: schema, url: source, allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.autosaveEnabled = false
        context.insert(IndependentGuestAlienModel(content: "synthetic-alien"))
        try context.save()
        let sourceFiles = try fm.contentsOfDirectory(atPath: alienRoot.path)
        XCTAssertTrue(sourceFiles.contains("GuestRepository.sqlite-wal"), "must exercise a real live WAL")
        for name in sourceFiles where name.hasPrefix("GuestRepository.sqlite") {
            let copy = root.appendingPathComponent(name)
            try fm.copyItem(at: alienRoot.appendingPathComponent(name), to: copy)
            try exclude(copy)
        }
        let before = try storeBytes(root)
        XCTAssertThrowsError(try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .openExisting, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? GuestRepositoryError, .unsupportedVersion)
        }
        XCTAssertEqual(try storeBytes(root), before)
        withExtendedLifetime((container, context)) {}
    }

    func testCorruptStoreAndUnknownMarkerPreserveOriginalBytes() throws {
        for unknownVersion in [false, true] {
            let root = try detachedStore()
            for name in ["GuestRepository.sqlite", "GuestRepository.sqlite-wal", "GuestRepository.sqlite-shm"] {
                let file = root.appendingPathComponent(name)
                try Data(("synthetic-corrupt-" + name).utf8).write(to: file)
                try exclude(file)
            }
            if unknownVersion {
                let marker = root.appendingPathComponent("repository.version")
                let bytes = "guest-local-repository:987\nworkspace:\(identity().workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity().deviceID.rawValue.uuidString.lowercased())\n"
                try Data(bytes.utf8).write(to: marker)
                try exclude(marker)
            }
            let before = try storeBytes(root)
            XCTAssertThrowsError(try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .openExisting, protectionCheck: { _ in })) { error in
                if unknownVersion { XCTAssertEqual(error as? GuestRepositoryError, .unsupportedVersion) }
            }
            XCTAssertEqual(try storeBytes(root), before)
        }
    }
}
#endif
