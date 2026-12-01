import Darwin
import Foundation

protocol MedsPreferenceStoring: Sendable {
    func load() async throws -> Bool
    func save(_ enabled: Bool) async throws
}

/// A single-process, device-local preference store. This does not store medication records.
actor ProtectedMedsPreferenceStore: MedsPreferenceStoring {
    private struct Record: Codable {
        let version: Int
        let enabled: Bool
    }

    private enum StorageError: Error {
        case invalidRecord, protectionUnavailable
    }

    private let directory: URL?
    #if DEBUG
    private let verification: (@Sendable (URL) throws -> Void)?

    init(directory: URL? = nil, verification: (@Sendable (URL) throws -> Void)? = nil) {
        self.directory = directory
        self.verification = verification
    }
    #else

    init(directory: URL? = nil) {
        self.directory = directory
    }
    #endif

    func load() throws -> Bool {
        let folder = try protectedDirectory()
        let fileURL = folder.appendingPathComponent("medication-mode.json", isDirectory: false)
        let attributes: [FileAttributeKey: Any]
        do {
            attributes = try FileManager.default.attributesOfItem(atPath: fileURL.path)
        } catch let error as CocoaError where error.code == .fileReadNoSuchFile || error.code == .fileNoSuchFile {
            return false
        }
        guard attributes[.type] as? FileAttributeType == .typeRegular else { throw StorageError.invalidRecord }
        try verifyProtection(at: fileURL)
        let handle = try FileHandle(forReadingFrom: fileURL)
        defer { try? handle.close() }
        let data = try handle.read(upToCount: 1_025) ?? Data()
        guard data.count <= 1_024 else { throw StorageError.invalidRecord }
        let record = try JSONDecoder().decode(Record.self, from: data)
        guard record.version == 1 else { throw StorageError.invalidRecord }
        return record.enabled
    }

    func save(_ enabled: Bool) throws {
        let folder = try protectedDirectory()
        let fileURL = folder.appendingPathComponent("medication-mode.json", isDirectory: false)
        let temporaryURL = folder.appendingPathComponent(".preference-\(UUID().uuidString).tmp", isDirectory: false)
        let data = try JSONEncoder().encode(Record(version: 1, enabled: enabled))
        defer { try? FileManager.default.removeItem(at: temporaryURL) }
        try data.write(to: temporaryURL, options: [.withoutOverwriting, .completeFileProtection])
        try FileManager.default.setAttributes(
            [.protectionKey: FileProtectionType.complete, .posixPermissions: 0o600],
            ofItemAtPath: temporaryURL.path
        )
        var protectedFile = temporaryURL
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try protectedFile.setResourceValues(values)
        try verifyProtection(at: temporaryURL)
        let handle = try FileHandle(forWritingTo: temporaryURL)
        defer { try? handle.close() }
        try handle.synchronize()
        guard rename(temporaryURL.path, fileURL.path) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
    }

    private func protectedDirectory() throws -> URL {
        let folder: URL
        if let directory {
            folder = directory
        } else {
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true)
            folder = support.appendingPathComponent("PrivatePreferences", isDirectory: true)
        }
        let attributes: [FileAttributeKey: Any] = [
            .protectionKey: FileProtectionType.complete, .posixPermissions: 0o700
        ]
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true, attributes: attributes)
        try FileManager.default.setAttributes(attributes, ofItemAtPath: folder.path)
        var protectedFolder = folder
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try protectedFolder.setResourceValues(values)
        try verifyProtection(at: folder)
        return folder
    }

    private func verifyProtection(at url: URL) throws {
        #if DEBUG
        if let verification {
            try verification(url)
            return
        }
        #endif
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        let excluded = try url.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        guard attributes[.protectionKey] as? FileProtectionType == .complete, excluded == true else {
            throw StorageError.protectionUnavailable
        }
    }
}

#if DEBUG
/// Used only when explicitly selected by UI automation; never reads product storage.
actor SyntheticMedsPreferenceStore: MedsPreferenceStoring {
    enum Mode { case persistent, unavailable }
    private enum Failure: Error { case unavailable, invalid }
    private let mode: Mode

    init(mode: Mode) { self.mode = mode }

    func load() throws -> Bool {
        guard mode == .persistent else { throw Failure.unavailable }
        let url = try syntheticFile()
        let data: Data
        do {
            data = try Data(contentsOf: url)
        } catch let error as CocoaError where error.code == .fileReadNoSuchFile || error.code == .fileNoSuchFile {
            return false
        }
        if data == Data("on".utf8) { return true }
        if data == Data("off".utf8) { return false }
        throw Failure.invalid
    }

    func save(_ enabled: Bool) throws {
        guard mode == .persistent else { throw Failure.unavailable }
        try Data((enabled ? "on" : "off").utf8).write(to: syntheticFile(), options: .atomic)
    }

    private func syntheticFile() throws -> URL {
        let caches = try FileManager.default.url(for: .cachesDirectory, in: .userDomainMask,
                                                 appropriateFor: nil, create: true)
        let directory = caches.appendingPathComponent("SyntheticMedsUITests", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        return directory.appendingPathComponent("synthetic-mode.txt", isDirectory: false)
    }
}
#endif
