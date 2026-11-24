import Foundation
import NavigationState

/// Opaque bounded compare token, in memory only. It is never diagnostic output or a persisted field.
public struct StudyReceiptRevision: Equatable, Sendable {
    fileprivate let bytes: Data?
}

public enum StudyReceiptRead: Equatable, Sendable {
    case missing(StudyReceiptRevision)
    case loaded(StudyDismissalReceipt, StudyReceiptRevision)
    case corrupt(StudyReceiptRevision)
    case futureVersion(StudyReceiptRevision)
    case unavailable

    var revision: StudyReceiptRevision? {
        switch self {
        case let .missing(value), let .loaded(_, value), let .corrupt(value), let .futureVersion(value): value
        case .unavailable: nil
        }
    }
}

public struct StudyReceiptWrite: Sendable {
    public let receipt: StudyDismissalReceipt
    fileprivate let expected: StudyReceiptRevision
    fileprivate let priorGeneration: UUID?

    public static func dismissal(generation: UUID, expecting revision: StudyReceiptRevision) -> Self {
        Self(receipt: StudyDismissalReceipt(generation: generation, returnCardDismissed: true), expected: revision, priorGeneration: nil)
    }

    public static func reset(generation: UUID, expecting revision: StudyReceiptRevision, priorGeneration: UUID?) -> Self {
        Self(receipt: StudyDismissalReceipt(generation: generation, returnCardDismissed: false), expected: revision, priorGeneration: priorGeneration)
    }
}

public enum StudyReceiptWriteResult: Equatable, Sendable {
    case saved(StudyDismissalReceipt, StudyReceiptRevision)
    case stale, cancelled, unavailable
}

public protocol StudyReceiptStorage: Sendable {
    func read() async -> StudyReceiptRead
    func write(_ command: StudyReceiptWrite) async -> StudyReceiptWriteResult
}

/// Synchronous so the store actor never yields inside a compare/write transaction.
public protocol StudyReceiptFilePort: Sendable {
    func read(at url: URL, maximumBytes: Int) throws -> Data?
    func replaceAtomically(_ data: Data, at url: URL) throws
}

public struct FoundationStudyReceiptFiles: StudyReceiptFilePort {
    public init() {}

    public func read(at url: URL, maximumBytes: Int) throws -> Data? {
        guard url.isFileURL else { throw CocoaError(.fileReadUnsupportedScheme) }
        let attributes: [FileAttributeKey: Any]
        do { attributes = try FileManager.default.attributesOfItem(atPath: url.path) }
        catch let error as CocoaError where error.code == .fileReadNoSuchFile || error.code == .fileNoSuchFile { return nil }
        guard attributes[.type] as? FileAttributeType == .typeRegular else { throw CocoaError(.fileReadUnsupportedScheme) }
        let file = try FileHandle(forReadingFrom: url)
        defer { try? file.close() }
        var bytes = Data()
        while bytes.count <= maximumBytes {
            let chunk = try file.read(upToCount: maximumBytes + 1 - bytes.count) ?? Data()
            if chunk.isEmpty {
                break
            }
            bytes.append(chunk)
        }
        return bytes
    }

    public func replaceAtomically(_ data: Data, at url: URL) throws {
        guard url.isFileURL else { throw CocoaError(.fileWriteUnsupportedScheme) }
        let directory = url.deletingLastPathComponent()
        var attributes: [FileAttributeKey: Any] = [.posixPermissions: 0o700]
        #if os(iOS)
            attributes[.protectionKey] = FileProtectionType.complete
        #endif
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true, attributes: attributes)
        try FileManager.default.setAttributes(attributes, ofItemAtPath: directory.path)
        var excluded = URLResourceValues()
        excluded.isExcludedFromBackup = true
        var protectedDirectory = directory
        try protectedDirectory.setResourceValues(excluded)
        #if os(iOS)
            try data.write(to: url, options: [.atomic, .completeFileProtection])
            try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete, .posixPermissions: 0o600], ofItemAtPath: url.path)
        #else
            try data.write(to: url, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        #endif
        var protectedFile = url
        try protectedFile.setResourceValues(excluded)
        let file = try FileHandle(forWritingTo: url)
        defer { try? file.close() }
        try file.synchronize()
    }
}

/// One owner per URL, private process storage only. No app group or multi-process lock is offered.
public actor StudyReceiptStore: StudyReceiptStorage {
    public static let maximumBytes = 4096
    private let url: URL
    private let files: any StudyReceiptFilePort

    public init(url: URL, files: any StudyReceiptFilePort = FoundationStudyReceiptFiles()) {
        self.url = url
        self.files = files
    }

    public func read() -> StudyReceiptRead {
        do {
            guard let bytes = try files.read(at: url, maximumBytes: Self.maximumBytes) else {
                return .missing(StudyReceiptRevision(bytes: nil))
            }
            guard bytes.count <= Self.maximumBytes else { return .unavailable }
            let revision = StudyReceiptRevision(bytes: bytes)
            do { return try .loaded(JSONDecoder().decode(StudyDismissalReceipt.self, from: bytes), revision) }
            catch StudyReceiptDecodeError.unsupportedVersion { return .futureVersion(revision) }
            catch { return .corrupt(revision) }
        } catch { return .unavailable }
    }

    public func write(_ command: StudyReceiptWrite) -> StudyReceiptWriteResult {
        guard !Task.isCancelled else { return .cancelled }
        do {
            let current = try files.read(at: url, maximumBytes: Self.maximumBytes)
            guard current.map({ $0.count <= Self.maximumBytes }) ?? true else { return .unavailable }
            let sameRevision = current == command.expected.bytes
            let samePriorGeneration: Bool = if !command.receipt.returnCardDismissed,
                                               let prior = command.priorGeneration, let current,
                                               let receipt = try? JSONDecoder().decode(StudyDismissalReceipt.self, from: current)
            {
                receipt.generation == prior
            } else {
                false
            }
            guard sameRevision || samePriorGeneration else { return .stale }
            guard !Task.isCancelled else { return .cancelled }
            let bytes = try JSONEncoder().encode(command.receipt)
            try files.replaceAtomically(bytes, at: url)
            return .saved(command.receipt, StudyReceiptRevision(bytes: bytes))
        } catch { return .unavailable }
    }
}
