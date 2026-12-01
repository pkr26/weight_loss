import Darwin
import Foundation
import CoreData
import SQLite3
import SwiftData
import Synchronization

/// Generic failures never contain file paths, records, or underlying framework errors.
public enum ProtectedFixtureStoreError: Error, Equatable, Sendable {
    case unavailable
    case busy
    case unsupportedVersion
    case invalidState
}

private enum ProtectionVerification: Sendable {
    case platform
    #if DEBUG
    case synthetic(@Sendable (URL) throws -> Void)
    #endif
}

/// SwiftData does not provide a synchronous close/quiescence guarantee. Keep
/// containers and the exclusive descriptors alive until process termination;
/// the OS then releases descriptors even after an abrupt termination.
private enum ProcessLifetimeResources {
    private static let descriptors = Mutex<[Int32]>([])
    private static let containers = Mutex<[ModelContainer]>([])

    static func retainDescriptor(_ descriptor: Int32) {
        descriptors.withLock { $0.append(descriptor) }
    }

    static func retainContainer(_ container: ModelContainer) {
        containers.withLock { $0.append(container) }
    }
}

/// Opens only a synthetic bootstrap schema; it is not a health-data repository.
/// Future persistence operations must recheck directory, SQLite and sidecars
/// before/after every operation that may create or replace files. Backup
/// exclusion is a system hint and is not proof of a device backup's contents.
public actor ProtectedFixtureStore {
    private var container: ModelContainer?
    private let directory: URL
    private let verifier: ProtectionVerification
    private var invalidated = false

    /// The production path is fixed to the app's private Application Support.
    public init() throws {
        #if os(iOS)
        let root = try Self.privateApplicationSupport()
        let opened = try Self.open(directory: root.appendingPathComponent("SyntheticStoreBootstrap", isDirectory: true),
                                   verifier: .platform)
        container = opened.container
        directory = opened.directory
        verifier = .platform
        #else
        throw ProtectedFixtureStoreError.unavailable
        #endif
    }

    #if DEBUG
    /// Test-only injection is limited to a child of the process temporary directory.
    /// Backup exclusion and file layout checks still run. The injected closure
    /// replaces only the platform protection-attribute check for synthetic data.
    public init(syntheticDirectory: URL, protectionCheck: @escaping @Sendable (URL) throws -> Void) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let candidate = syntheticDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard candidate.pathComponents.count > root.pathComponents.count,
              Array(candidate.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw ProtectedFixtureStoreError.invalidState
        }
        let selected = ProtectionVerification.synthetic(protectionCheck)
        let opened = try Self.open(directory: candidate, verifier: selected)
        container = opened.container
        directory = opened.directory
        verifier = selected
    }

    /// Exercises the unmodified platform verifier against an isolated test directory.
    public init(syntheticDirectoryWithPlatformVerifier testDirectory: URL) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let candidate = testDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard candidate.pathComponents.count > root.pathComponents.count,
              Array(candidate.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw ProtectedFixtureStoreError.invalidState
        }
        let opened = try Self.open(directory: candidate, verifier: .platform)
        container = opened.container
        directory = opened.directory
        verifier = .platform
    }
    #endif

    /// Rechecks the current on-disk files. It cannot guarantee future sidecars.
    public func recheckProtection() throws {
        guard !invalidated else { throw ProtectedFixtureStoreError.unavailable }
        do {
            try Self.verifyDirectoryAndFiles(directory, verifier: verifier, requireStore: true)
        } catch {
            invalidated = true
            throw Self.safeError(error)
        }
    }

    #if DEBUG
    /// Synthetic test fixture operations are absent from Release builds.
    public func writeSyntheticFixture(sequence: Int) throws {
        try recheckProtection()
        do {
            guard let container else { throw ProtectedFixtureStoreError.unavailable }
            let before = try Self.currentNames(in: directory)
            let context = ModelContext(container)
            context.autosaveEnabled = false
            context.insert(BootstrapFixtureSchemaV1.Fixture(id: UUID(), sequence: sequence))
            try context.save()
            try Self.excludeNewFiles(in: directory, excluding: before)
            try Self.verifyDirectoryAndFiles(directory, verifier: verifier, requireStore: true)
        } catch {
            invalidated = true
            throw Self.safeError(error)
        }
    }

    public func readSyntheticFixtureSequences() throws -> [Int] {
        try recheckProtection()
        do {
            guard let container else { throw ProtectedFixtureStoreError.unavailable }
            let before = try Self.currentNames(in: directory)
            let context = ModelContext(container)
            context.autosaveEnabled = false
            let result = try context.fetch(FetchDescriptor<BootstrapFixtureSchemaV1.Fixture>()).map(\.sequence).sorted()
            try Self.excludeNewFiles(in: directory, excluding: before)
            try Self.verifyDirectoryAndFiles(directory, verifier: verifier, requireStore: true)
            return result
        } catch {
            invalidated = true
            throw Self.safeError(error)
        }
    }
    #endif
}

private extension ProtectedFixtureStore {
    struct Opened {
        let container: ModelContainer
        let directory: URL
    }

    static let markerName = "bootstrap.version"
    static let markerBytes = Data("synthetic-schema:1.0.0\n".utf8)
    static let storeName = "SyntheticFixture.sqlite"
    static let lockName = ".bootstrap.lock"
    static let allowedNames: Set<String> = [
        markerName, storeName, storeName + "-wal", storeName + "-shm", lockName
    ]
    static let allowedPreflightNames: Set<String> = [
        "snapshot.sqlite", "snapshot.sqlite-wal", "snapshot.sqlite-shm"
    ]

    static func safeError(_ error: Error) -> ProtectedFixtureStoreError {
        (error as? ProtectedFixtureStoreError) ?? .unavailable
    }

    #if os(iOS)
    static func privateApplicationSupport() throws -> URL {
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true)
                    .pathComponents else { throw ProtectedFixtureStoreError.invalidState }
            return support
        } catch { throw safeError(error) }
    }
    #endif

    static func open(directory: URL, verifier: ProtectionVerification) throws -> Opened {
        var lock: Int32 = -1
        var transferred = false
        defer { if lock >= 0 && !transferred { Darwin.close(lock) } }
        do {
            let fileManager = FileManager.default
            let folder = directory.standardizedFileURL
            var info = stat()
            if lstat(folder.path, &info) != 0 {
                guard errno == ENOENT else { throw ProtectedFixtureStoreError.unavailable }
                try fileManager.createDirectory(at: folder, withIntermediateDirectories: false,
                                                attributes: [.protectionKey: FileProtectionType.complete,
                                                             .posixPermissions: 0o700])
                try excludeFromBackup(folder)
            }
            try verifyItem(folder, expectedDirectory: true, verifier: verifier)

            let lockURL = folder.appendingPathComponent(lockName)
            let namesBeforeLock = try currentNames(in: folder)
            guard namesBeforeLock.isSubset(of: allowedNames) else { throw ProtectedFixtureStoreError.invalidState }
            let lockAlreadyExists = namesBeforeLock.contains(lockName)
            if lockAlreadyExists { try verifyItem(lockURL, expectedDirectory: false, verifier: verifier) }
            lock = Darwin.open(lockURL.path, O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard lock >= 0 else { throw ProtectedFixtureStoreError.unavailable }
            var lockInfo = stat()
            guard fstat(lock, &lockInfo) == 0, (lockInfo.st_mode & S_IFMT) == S_IFREG,
                  lockInfo.st_nlink == 1 else { throw ProtectedFixtureStoreError.invalidState }
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw ProtectedFixtureStoreError.busy }
            if !lockAlreadyExists { try excludeFromBackup(lockURL) }
            try verifyItem(lockURL, expectedDirectory: false, verifier: verifier)

            let before = try currentNames(in: folder)
            guard before.isSubset(of: allowedNames) else { throw ProtectedFixtureStoreError.invalidState }
            for name in before where name != lockName {
                try verifyItem(folder.appendingPathComponent(name), expectedDirectory: false, verifier: verifier)
            }
            let hasMarker = before.contains(markerName)
            let hasStore = before.contains(storeName)
            guard hasMarker == hasStore else { throw ProtectedFixtureStoreError.invalidState }
            if hasMarker {
                let marker = try readMarker(in: folder)
                guard marker == markerBytes else { throw ProtectedFixtureStoreError.unsupportedVersion }
                let size = try fileManager.attributesOfItem(atPath: folder.appendingPathComponent(storeName).path)[.size] as? NSNumber
                guard let size, size.uint64Value > 0 else { throw ProtectedFixtureStoreError.invalidState }
                // An external marker cannot prove the SQLite store's real schema.
                // Inspect a protected copy before SwiftData can auto-migrate the
                // original, comparing public Core Data version metadata with a
                // fresh V1 reference generated on this same runtime.
                try verifyExistingSchema(in: folder, verifier: verifier)
            } else {
                guard before == [lockName] else { throw ProtectedFixtureStoreError.invalidState }
                let markerURL = folder.appendingPathComponent(markerName)
                try markerBytes.write(to: markerURL, options: [.withoutOverwriting, .completeFileProtection])
                try excludeFromBackup(markerURL)
                try verifyItem(markerURL, expectedDirectory: false, verifier: verifier)
            }

            let previousNames = try currentNames(in: folder)
            let schema = Schema(versionedSchema: BootstrapFixtureSchemaV1.self)
            let storeURL = folder.appendingPathComponent(storeName)
            let configuration = ModelConfiguration("SyntheticBootstrap", schema: schema, url: storeURL,
                                                   allowsSave: true, cloudKitDatabase: .none)
            guard configuration.url.standardizedFileURL == storeURL.standardizedFileURL,
                  configuration.groupAppContainerIdentifier == nil,
                  configuration.cloudKitContainerIdentifier == nil else {
                throw ProtectedFixtureStoreError.invalidState
            }
            // Once SwiftData may touch the original, keep the lock through
            // process exit even if initialization or a later check fails.
            ProcessLifetimeResources.retainDescriptor(lock)
            transferred = true
            let container = try ModelContainer(for: schema, migrationPlan: BootstrapFixtureMigrationPlan.self,
                                               configurations: [configuration])
            ProcessLifetimeResources.retainContainer(container)
            try excludeNewFiles(in: folder, excluding: previousNames)
            try verifyDirectoryAndFiles(folder, verifier: verifier, requireStore: true)
            return Opened(container: container, directory: folder)
        } catch { throw safeError(error) }
    }

    static func currentNames(in directory: URL) throws -> Set<String> {
        Set(try FileManager.default.contentsOfDirectory(atPath: directory.path))
    }

    static func verifyExistingSchema(in folder: URL, verifier: ProtectionVerification) throws {
        let manager = FileManager.default
        let root = try syntheticTemporaryRoot(for: folder, verifier: verifier)
        let scratch = root.appendingPathComponent(".schema-preflight-\(UUID().uuidString)", isDirectory: true)
        // Claim a genuinely new directory; never adopt a pre-existing path.
        guard Darwin.mkdir(scratch.path, 0o700) == 0 else { throw ProtectedFixtureStoreError.unavailable }
        var outcome: Result<Void, Error>
        var verifiedNames = Set<String>()
        do {
            try manager.setAttributes([.protectionKey: FileProtectionType.complete,
                                       .posixPermissions: 0o700], ofItemAtPath: scratch.path)
            try excludeFromBackup(scratch)
            try verifyItem(scratch, expectedDirectory: true, verifier: verifier)
            let copyURL = scratch.appendingPathComponent("snapshot.sqlite")
            for suffix in ["", "-wal", "-shm"] {
                let source = folder.appendingPathComponent(storeName + suffix)
                if (try currentNames(in: folder)).contains(storeName + suffix) {
                    try verifyItem(source, expectedDirectory: false, verifier: verifier)
                    let copy = scratch.appendingPathComponent("snapshot.sqlite" + suffix)
                    try manager.copyItem(at: source, to: copy)
                    try excludeFromBackup(copy)
                    try verifyItem(copy, expectedDirectory: false, verifier: verifier)
                    verifiedNames.insert(copy.lastPathComponent)
                }
            }
            let expected = try syntheticReferenceMetadata(for: folder, verifier: verifier)
            guard (try currentNames(in: scratch)).isSubset(of: allowedPreflightNames) else {
                throw ProtectedFixtureStoreError.invalidState
            }
            let options: [AnyHashable: Any] = [NSReadOnlyPersistentStoreOption: true]
            let actual = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType,
                                                                                       at: copyURL, options: options)
            guard let actualHashes = actual[NSStoreModelVersionHashesKey] as? [String: Data], !actualHashes.isEmpty,
                  let expectedHashes = expected[NSStoreModelVersionHashesKey] as? [String: Data],
                  actualHashes == expectedHashes,
                  let actualVersions = actual[NSStoreModelVersionIdentifiersKey] as? [String],
                  let expectedVersions = expected[NSStoreModelVersionIdentifiersKey] as? [String],
                  !actualVersions.isEmpty, actualVersions.sorted() == expectedVersions.sorted() else {
                throw ProtectedFixtureStoreError.unsupportedVersion
            }
            try checkSnapshotIntegrity(copyURL)
            outcome = .success(())
        } catch {
            outcome = .failure(error)
        }
        do {
            // Even a failed metadata/SQLite read can create sidecars. New files
            // inherit the protected/excluded parent; inspect each actual file.
            try verifyItem(scratch, expectedDirectory: true, verifier: verifier)
            let afterReads = try currentNames(in: scratch)
            guard afterReads.isSubset(of: allowedPreflightNames) else { throw ProtectedFixtureStoreError.invalidState }
            for name in afterReads {
                let file = scratch.appendingPathComponent(name)
                if !verifiedNames.contains(name) { try excludeFromBackup(file) }
                try verifyItem(file, expectedDirectory: false, verifier: verifier)
            }
        } catch {
            throw safeError(error)
        }
        // Core Data does not document synchronous metadata-reader teardown.
        // Do not unlink snapshot files while any handles might remain open.
        // Synthetic-only copies stay in protected/excluded app-private temp.
        try outcome.get()
    }

    /// A fresh reference contains only the synthetic model and is held for the
    /// process lifetime. It is not removed while SwiftData may still have SQLite
    /// handles; the OS can purge its app-private temp directory after termination.
    static func syntheticReferenceMetadata(for storeFolder: URL, verifier: ProtectionVerification) throws -> [String: Any] {
        let root = try syntheticTemporaryRoot(for: storeFolder, verifier: verifier)
        let folder = root.appendingPathComponent(".synthetic-schema-reference-\(UUID().uuidString)", isDirectory: true)
        guard Darwin.mkdir(folder.path, 0o700) == 0 else { throw ProtectedFixtureStoreError.unavailable }
        try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete,
                                               .posixPermissions: 0o700], ofItemAtPath: folder.path)
        try excludeFromBackup(folder)
        try verifyItem(folder, expectedDirectory: true, verifier: verifier)
        let referenceURL = folder.appendingPathComponent("reference.sqlite")
        let schema = Schema(versionedSchema: BootstrapFixtureSchemaV1.self)
        let config = ModelConfiguration("SyntheticBootstrap", schema: schema, url: referenceURL,
                                        allowsSave: true, cloudKitDatabase: .none)
        guard config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else {
            throw ProtectedFixtureStoreError.invalidState
        }
        let container = try ModelContainer(for: schema, migrationPlan: BootstrapFixtureMigrationPlan.self,
                                           configurations: [config])
        ProcessLifetimeResources.retainContainer(container)
        let allowed: Set<String> = ["reference.sqlite", "reference.sqlite-wal", "reference.sqlite-shm"]
        let initial = try currentNames(in: folder)
        guard initial.isSubset(of: allowed), initial.contains("reference.sqlite") else {
            throw ProtectedFixtureStoreError.invalidState
        }
        for name in initial {
            let file = folder.appendingPathComponent(name)
            try excludeFromBackup(file)
            try verifyItem(file, expectedDirectory: false, verifier: verifier)
        }
        let metadata = try NSPersistentStoreCoordinator.metadataForPersistentStore(
            ofType: NSSQLiteStoreType, at: referenceURL, options: [NSReadOnlyPersistentStoreOption: true])
        try verifyItem(folder, expectedDirectory: true, verifier: verifier)
        let after = try currentNames(in: folder)
        guard after.isSubset(of: allowed), after.contains("reference.sqlite") else {
            throw ProtectedFixtureStoreError.invalidState
        }
        for name in after {
            let file = folder.appendingPathComponent(name)
            if !initial.contains(name) { try excludeFromBackup(file) }
            try verifyItem(file, expectedDirectory: false, verifier: verifier)
        }
        return metadata
    }

    static func syntheticTemporaryRoot(for storeFolder: URL, verifier: ProtectionVerification) throws -> URL {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        #if DEBUG
        // Keep injected synthetic reference fixtures beneath the test's own
        // parent so its external harness can remove them after process exit.
        if case .synthetic = verifier { return storeFolder.deletingLastPathComponent() }
        #endif
        #if os(iOS)
        let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
        guard root.pathComponents.count > home.pathComponents.count,
              Array(root.pathComponents.prefix(home.pathComponents.count)) == home.pathComponents else {
            throw ProtectedFixtureStoreError.invalidState
        }
        #endif
        return root
    }

    /// Integrity check is run only on the excluded/protected snapshot, never the
    /// original. It detects structural damage but is not a recovery guarantee.
    static func checkSnapshotIntegrity(_ url: URL) throws {
        var database: OpaquePointer?
        let openStatus = sqlite3_open_v2(url.path, &database, SQLITE_OPEN_READONLY | SQLITE_OPEN_NOMUTEX, nil)
        defer { if let database { sqlite3_close(database) } }
        guard openStatus == SQLITE_OK, let database else { throw ProtectedFixtureStoreError.invalidState }
        var statement: OpaquePointer?
        guard sqlite3_prepare_v2(database, "PRAGMA integrity_check", -1, &statement, nil) == SQLITE_OK,
              let statement else { throw ProtectedFixtureStoreError.invalidState }
        defer { sqlite3_finalize(statement) }
        guard sqlite3_step(statement) == SQLITE_ROW,
              let result = sqlite3_column_text(statement, 0),
              String(cString: result) == "ok", sqlite3_step(statement) == SQLITE_DONE else {
            throw ProtectedFixtureStoreError.invalidState
        }
    }

    static func excludeNewFiles(in directory: URL, excluding existingNames: Set<String>) throws {
        let names = try currentNames(in: directory)
        guard names.isSubset(of: allowedNames) else { throw ProtectedFixtureStoreError.invalidState }
        for name in names.subtracting(existingNames) {
            let url = directory.appendingPathComponent(name)
            try verifyRegularFileIdentity(url)
            try excludeFromBackup(url)
        }
    }

    static func verifyDirectoryAndFiles(_ directory: URL, verifier: ProtectionVerification, requireStore: Bool) throws {
        try verifyItem(directory, expectedDirectory: true, verifier: verifier)
        let names = try currentNames(in: directory)
        guard names.isSubset(of: allowedNames), names.contains(lockName), names.contains(markerName),
              !requireStore || names.contains(storeName) else { throw ProtectedFixtureStoreError.invalidState }
        for name in names { try verifyItem(directory.appendingPathComponent(name), expectedDirectory: false, verifier: verifier) }
        guard try readMarker(in: directory) == markerBytes else {
            throw ProtectedFixtureStoreError.unsupportedVersion
        }
    }

    static func verifyRegularFileIdentity(_ url: URL) throws {
        var info = stat()
        guard lstat(url.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
            throw ProtectedFixtureStoreError.invalidState
        }
    }

    static func readMarker(in directory: URL) throws -> Data {
        let url = directory.appendingPathComponent(markerName)
        let handle = try FileHandle(forReadingFrom: url)
        defer { try? handle.close() }
        // Bound reads even if a corrupt file is unexpectedly large.
        return try handle.read(upToCount: markerBytes.count + 1) ?? Data()
    }

    static func verifyItem(_ url: URL, expectedDirectory: Bool, verifier: ProtectionVerification) throws {
        var info = stat()
        guard lstat(url.path, &info) == 0 else { throw ProtectedFixtureStoreError.unavailable }
        if expectedDirectory {
            guard (info.st_mode & S_IFMT) == S_IFDIR else { throw ProtectedFixtureStoreError.invalidState }
        } else {
            guard (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
                throw ProtectedFixtureStoreError.invalidState
            }
        }
        // URL caches resource values; a file operation can change backup exclusion
        // after an earlier check. Query fresh state on every verification.
        var freshURL = URL(fileURLWithPath: url.path, isDirectory: expectedDirectory)
        freshURL.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        let excluded = try freshURL.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        guard excluded == true else { throw ProtectedFixtureStoreError.unavailable }
        switch verifier {
        case .platform:
            let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
            guard attributes[.protectionKey] as? FileProtectionType == .complete else {
                throw ProtectedFixtureStoreError.unavailable
            }
        #if DEBUG
        case .synthetic(let verify):
            try verify(url)
        #endif
        }
    }

    static func excludeFromBackup(_ url: URL) throws {
        var target = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try target.setResourceValues(values)
    }
}
