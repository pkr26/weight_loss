import Foundation
import NavigationState
import StudyPersistence

private enum ReceiptFixtureError: Error { case injectedFailure, permissionFixtureUnavailable }

private struct ReceiptFixture {
    let directory = FileManager.default.temporaryDirectory.appendingPathComponent("navigation-study-receipt-" + UUID().uuidString, isDirectory: true)
    var url: URL {
        directory.appendingPathComponent("receipt.json")
    }

    func remove() {
        try? FileManager.default.removeItem(at: directory)
    }
}

private struct FailingReceiptFiles: StudyReceiptFilePort {
    let unreadable: Bool
    func read(at _: URL, maximumBytes _: Int) throws -> Data? {
        if unreadable {
            throw ReceiptFixtureError.injectedFailure
        }
        return nil
    }

    func replaceAtomically(_: Data, at _: URL) throws {
        throw ReceiptFixtureError.injectedFailure
    }
}

private struct WriteThenFailReceiptFiles: StudyReceiptFilePort {
    func read(at url: URL, maximumBytes: Int) throws -> Data? {
        try FoundationStudyReceiptFiles().read(at: url, maximumBytes: maximumBytes)
    }

    func replaceAtomically(_ data: Data, at url: URL) throws {
        try FoundationStudyReceiptFiles().replaceAtomically(data, at: url)
        throw ReceiptFixtureError.injectedFailure
    }
}

extension NavigationCheckSuite {
    private func requireExpectedReceiptRevision(_ result: StudyReceiptRead, file: StaticString = #filePath, line: UInt = #line) throws -> StudyReceiptRevision {
        switch result {
        case let .missing(value), let .loaded(_, value), let .corrupt(value), let .futureVersion(value): value
        case .unavailable:
            try requireExpectedModelValue(nil as StudyReceiptRevision?, "Expected readable receipt result under this fixture", file: file, line: line)
        }
    }

    func testActualReceiptPortDoesNotTreatPermissionDenialAsMissing() async throws {
        let fixture = ReceiptFixture()
        try FileManager.default.createDirectory(at: fixture.directory, withIntermediateDirectories: true)
        defer {
            try? FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: fixture.directory.path)
            fixture.remove()
        }
        try Data("synthetic non-health fixture".utf8).write(to: fixture.url)
        try FileManager.default.setAttributes([.posixPermissions: 0], ofItemAtPath: fixture.directory.path)
        let observedCode: CocoaError.Code
        do {
            _ = try FileManager.default.attributesOfItem(atPath: fixture.url.path)
            throw ReceiptFixtureError.permissionFixtureUnavailable
        } catch let error as CocoaError {
            guard error.code != .fileReadNoSuchFile, error.code != .fileNoSuchFile else {
                throw ReceiptFixtureError.permissionFixtureUnavailable
            }
            observedCode = error.code
        }
        print("Receipt permission fixture observed nonmissing CocoaError code \(observedCode.rawValue)")
        let store = StudyReceiptStore(url: fixture.url)
        await expect(store.read() == .unavailable, "A permission error must not become an absent receipt")
    }

    func testReceiptRealFileFreshStoreReloadAndMinimalPayload() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        let initial = await store.read()
        guard case .missing = initial else { fail("Missing receipt must remain explicit"); return }
        let generation = UUID()
        let result = try await store.write(.dismissal(generation: generation, expecting: requireExpectedReceiptRevision(initial)))
        guard case let .saved(saved, _) = result else { fail("Actual receipt write did not succeed"); return }
        expect(saved.generation == generation && saved.returnCardDismissed && saved.schemaVersion == 1)
        let bytes = try Data(contentsOf: fixture.url)
        let object = try requireFixture(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
        expect(Set(object.keys) == ["schemaVersion", "generation", "returnCardDismissed"])
        expect(object["schemaVersion"] as? Int == 1 && object["returnCardDismissed"] as? Bool == true)
        expect(object["generation"] as? String == generation.uuidString)
        expect(bytes.count < StudyReceiptStore.maximumBytes)
        let freshStore = StudyReceiptStore(url: fixture.url)
        let restored = await freshStore.read()
        guard case let .loaded(receipt, _) = restored else { fail("Fresh store could not reload the receipt"); return }
        expect(receipt == saved)
        var freshPresentation = StudyReceiptPresentation()
        let load = freshPresentation.beginLoad()
        expect(freshPresentation.confirmedDismissal == nil && freshPresentation.status == .loading)
        expect(freshPresentation.completeLoad(restored, for: load) == .dismissReturn)
        expect(freshPresentation.confirmedDismissal == true && freshPresentation.status == .restored)
        var flow = StudyFlowState()
        let history = flow.illustrativeHistoryCards
        flow.chooseReturn(.dismissed)
        expect(!flow.projection(for: .today).returnPromptVisible && flow.illustrativeHistoryCards == history)
        expect(flow.experience == .fasting && flow.eligibilityFixture == .unknown && flow.dataExample == .missing)
        let attributes = try FileManager.default.attributesOfItem(atPath: fixture.url.path)
        expect((attributes[.posixPermissions] as? NSNumber)?.intValue == 0o600)
        expect(try fixture.url.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true)
        expect(try fixture.directory.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true)
    }

    func testReceiptMalformedFutureAndUnavailableRemainUnknown() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        try FileManager.default.createDirectory(at: fixture.directory, withIntermediateDirectories: true)
        let store = StudyReceiptStore(url: fixture.url)
        let generation = UUID().uuidString
        let invalid: [(String, Bool)] = [
            ("{", false),
            ("{}", false),
            ("{\"schemaVersion\":0,\"generation\":\"\(generation)\",\"returnCardDismissed\":false}", false),
            ("{\"schemaVersion\":1,\"generation\":\"invalid\",\"returnCardDismissed\":true}", false),
            ("{\"schemaVersion\":1,\"generation\":\"\(generation)\",\"returnCardDismissed\":0}", false),
            ("{\"schemaVersion\":1,\"generation\":\"\(generation)\",\"returnCardDismissed\":true,\"draft\":\"synthetic\"}", false),
            ("{\"schemaVersion\":2,\"generation\":\"\(generation)\",\"returnCardDismissed\":false}", true),
        ]
        for (payload, future) in invalid {
            try Data(payload.utf8).write(to: fixture.url, options: .atomic)
            let result = await store.read()
            if future {
                guard case .futureVersion = result else { fail("Future receipt must be unsupported"); continue }
            } else {
                guard case .corrupt = result else { fail("Malformed receipt must not be adopted"); continue }
            }
            var presentation = StudyReceiptPresentation()
            let operation = presentation.beginLoad()
            expect(presentation.completeLoad(result, for: operation) == .none)
            expect(presentation.confirmedDismissal == nil && !presentation.canDismissOnDevice)
            expect(presentation.status == (future ? .futureVersion : .corrupt))
            expect(presentation.beginDismissal() == nil)
        }
        let future = await store.read()
        let reset = try await store.write(.reset(generation: UUID(), expecting: requireExpectedReceiptRevision(future), priorGeneration: nil))
        guard case let .saved(receipt, _) = reset else { fail("Explicit study-only future-receipt replacement failed"); return }
        expect(!receipt.returnCardDismissed && receipt.schemaVersion == 1)
        try Data(repeating: 65, count: StudyReceiptStore.maximumBytes + 30).write(to: fixture.url)
        await expect(store.read() == .unavailable)
        let unreadable = StudyReceiptStore(url: fixture.url, files: FailingReceiptFiles(unreadable: true))
        await expect(unreadable.read() == .unavailable)
        await expect(StudyReceiptStore(url: fixture.directory).read() == .unavailable)
        let nonFileURL = try requireFixture(URL(string: "https://example.invalid/receipt"))
        await expect(StudyReceiptStore(url: nonFileURL).read() == .unavailable)
        var presentation = StudyReceiptPresentation()
        let resetOperation = presentation.beginReset(studyIdentity: 1)
        expect(presentation.prepareReset(.unavailable, for: resetOperation) == nil)
        expect(presentation.status == .unavailable && presentation.confirmedDismissal == nil)
    }

    func testReceiptWriteErrorsNeverConfirmDismissalOrReset() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url, files: FailingReceiptFiles(unreadable: false))
        var presentation = StudyReceiptPresentation()
        let load = presentation.beginLoad()
        await presentation.completeLoad(store.read(), for: load)
        expect(presentation.status == .missing && presentation.confirmedDismissal == nil)
        let pending = try requireExpectedModelValue(presentation.beginDismissal())
        expect(presentation.status == .saving && presentation.confirmedDismissal == nil)
        let failure = await store.write(pending.command)
        expect(failure == .unavailable)
        expect(presentation.completeWrite(failure, for: pending.operation) == .none)
        expect(presentation.status == .unavailable && presentation.confirmedDismissal == nil)
        expect(!FileManager.default.fileExists(atPath: fixture.url.path))
        let operation = presentation.beginReset(studyIdentity: 1)
        expect(presentation.status == .resetting && presentation.confirmedDismissal == nil)
        let reset = try await requireExpectedModelValue(presentation.prepareReset(store.read(), for: operation))
        await presentation.completeWrite(store.write(reset.command), for: operation)
        expect(presentation.status == .unavailable && presentation.confirmedDismissal == nil)
        expect(presentation.studyIdentity == 1)
        expect(!FileManager.default.fileExists(atPath: fixture.url.path))
        let postWriteFailureStore = StudyReceiptStore(url: fixture.url, files: WriteThenFailReceiptFiles())
        var uncertain = StudyReceiptPresentation()
        let firstRead = uncertain.beginLoad()
        await uncertain.completeLoad(postWriteFailureStore.read(), for: firstRead)
        let uncertainWrite = try requireExpectedModelValue(uncertain.beginDismissal())
        let uncertainResult = await postWriteFailureStore.write(uncertainWrite.command)
        expect(uncertainResult == .unavailable)
        uncertain.completeWrite(uncertainResult, for: uncertainWrite.operation)
        expect(uncertain.status == .unavailable && uncertain.confirmedDismissal == nil)
        let reload = uncertain.beginLoad()
        await expect(uncertain.completeLoad(StudyReceiptStore(url: fixture.url).read(), for: reload) == .dismissReturn)
        expect(uncertain.confirmedDismissal == true, "An IO error cannot promise that a write was rolled back")
    }

    func testReceiptResetFencesBothOrdersOfPriorQueuedSave() async throws {
        for saveFirst in [true, false] {
            let fixture = ReceiptFixture()
            defer { fixture.remove() }
            let store = StudyReceiptStore(url: fixture.url)
            let absent = await store.read()
            let revision = try requireExpectedReceiptRevision(absent)
            let oldGeneration = UUID()
            let newGeneration = UUID()
            let oldSave = StudyReceiptWrite.dismissal(generation: oldGeneration, expecting: revision)
            let reset = StudyReceiptWrite.reset(generation: newGeneration, expecting: revision, priorGeneration: oldGeneration)
            if saveFirst {
                guard case .saved = await store.write(oldSave) else { fail("Initial queued save failed"); continue }
            }
            guard case .saved = await store.write(reset) else { fail("Reset must absorb only its own prior generation"); continue }
            await expect(store.write(oldSave) == .stale)
            let fresh = await StudyReceiptStore(url: fixture.url).read()
            guard case let .loaded(receipt, _) = fresh else { fail("Reset receipt unavailable"); continue }
            expect(receipt.generation == newGeneration && !receipt.returnCardDismissed)
        }
    }

    func testReceiptResetAndOldResetCannotOverwriteNewGeneration() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        let first = await store.read()
        let firstGeneration = UUID()
        guard case .saved = try await store.write(.dismissal(generation: firstGeneration, expecting: requireExpectedReceiptRevision(first))) else {
            fail("Initial generation missing"); return
        }
        let original = await store.read()
        let secondGeneration = UUID()
        let oldReset = try StudyReceiptWrite.reset(generation: secondGeneration, expecting: requireExpectedReceiptRevision(original), priorGeneration: firstGeneration)
        guard case .saved = await store.write(oldReset) else { fail("First reset failed"); return }
        let second = await store.read()
        let finalGeneration = UUID()
        guard case .saved = try await store.write(.reset(generation: finalGeneration, expecting: requireExpectedReceiptRevision(second), priorGeneration: secondGeneration)) else {
            fail("Second reset failed"); return
        }
        await expect(store.write(oldReset) == .stale)
        await expect(try store.write(.dismissal(generation: secondGeneration, expecting: requireExpectedReceiptRevision(second))) == .stale)
        guard case let .loaded(receipt, _) = await store.read() else { fail("Final receipt missing"); return }
        expect(receipt.generation == finalGeneration && !receipt.returnCardDismissed)
    }

    func testReceiptLateLoadsCannotOverrideNewChoiceOrIdentity() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        let absent = await store.read()
        let saved = try await store.write(.dismissal(generation: UUID(), expecting: requireExpectedReceiptRevision(absent)))
        guard case .saved = saved else { fail("Receipt fixture failed"); return }
        let restored = await store.read()
        var presentation = StudyReceiptPresentation()
        let oldLoad = presentation.beginLoad()
        let newLoad = presentation.beginLoad()
        expect(presentation.completeLoad(restored, for: oldLoad) == .ignored)
        expect(presentation.status == .loading && presentation.confirmedDismissal == nil)
        expect(presentation.completeLoad(restored, for: newLoad) == .dismissReturn)
        let pendingLoad = presentation.beginLoad()
        var flow = StudyFlowState()
        flow.chooseReturn(.continuedBreak)
        presentation.protectNewEphemeralChoice()
        expect(presentation.completeLoad(restored, for: pendingLoad) == .ignored)
        expect(flow.returnChoice == .continuedBreak && presentation.confirmedDismissal == nil)
        let beforeReset = presentation.beginLoad()
        let reset = presentation.beginReset(studyIdentity: 1)
        expect(presentation.completeLoad(restored, for: beforeReset) == .ignored)
        expect(presentation.status == .resetting && presentation.studyIdentity == 1 && presentation.confirmedDismissal == nil)
        let pending = try requireExpectedModelValue(presentation.prepareReset(restored, for: reset))
        expect(presentation.completeLoad(restored, for: reset) == .ignored, "Reset token is not a load token")
        let result = await store.write(pending.command)
        expect(presentation.completeWrite(result, for: reset) == .none)
        expect(presentation.status == .resetConfirmed && presentation.confirmedDismissal == false)
        expect(presentation.completeLoad(restored, for: beforeReset) == .ignored)
    }

    func testReceiptLateSaveAndCancellationRequireTruthfulReload() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        var presentation = StudyReceiptPresentation()
        let load = presentation.beginLoad()
        await presentation.completeLoad(store.read(), for: load)
        let pending = try requireExpectedModelValue(presentation.beginDismissal())
        let saved = await store.write(pending.command)
        let reset = presentation.beginReset(studyIdentity: 1)
        expect(presentation.completeWrite(saved, for: pending.operation) == .ignored)
        expect(presentation.status == .resetting && presentation.confirmedDismissal == nil)
        let resetWrite = try await requireExpectedModelValue(presentation.prepareReset(store.read(), for: reset))
        await presentation.completeWrite(store.write(resetWrite.command), for: reset)
        expect(presentation.status == .resetConfirmed && presentation.confirmedDismissal == false)
        expect(presentation.completeWrite(saved, for: pending.operation) == .ignored)
        let again = try requireExpectedModelValue(presentation.beginDismissal())
        let diskAlreadySaved = await store.write(again.command)
        presentation.cancelWaiting()
        expect(presentation.completeWrite(diskAlreadySaved, for: again.operation) == .ignored)
        expect(presentation.status == .cancelledUnknown && presentation.confirmedDismissal == nil)
        var afterReload = StudyReceiptPresentation(studyIdentity: 1)
        let reload = afterReload.beginLoad()
        await expect(afterReload.completeLoad(StudyReceiptStore(url: fixture.url).read(), for: reload) == .dismissReturn)
        expect(afterReload.confirmedDismissal == true)
        let cancelledReset = afterReload.beginReset(studyIdentity: 2)
        afterReload.cancelWaiting()
        await expect(afterReload.prepareReset(store.read(), for: cancelledReset) == nil)
        expect(afterReload.confirmedDismissal == nil && afterReload.status == .cancelledUnknown)
    }

    func testReceiptMismatchedWriteCompletionsCannotConfirm() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        let absent = await store.read()
        var presentation = StudyReceiptPresentation()
        let load = presentation.beginLoad()
        presentation.completeLoad(absent, for: load)
        let pending = try requireExpectedModelValue(presentation.beginDismissal())
        let wrong = try await store.write(.dismissal(generation: UUID(), expecting: requireExpectedReceiptRevision(absent)))
        expect(presentation.completeWrite(wrong, for: pending.operation) == .none)
        expect(presentation.status == .stale && presentation.confirmedDismissal == nil)
        let restore = presentation.beginLoad()
        let current = await store.read()
        presentation.completeLoad(current, for: restore)
        let second = try requireExpectedModelValue(presentation.beginDismissal())
        let wrongFlag = try await store.write(.reset(generation: second.command.receipt.generation, expecting: requireExpectedReceiptRevision(current), priorGeneration: nil))
        expect(presentation.completeWrite(wrongFlag, for: second.operation) == .none)
        expect(presentation.status == .stale && presentation.confirmedDismissal == nil)
        let newLoad = presentation.beginLoad()
        expect(presentation.completeWrite(wrong, for: newLoad) == .ignored)
        expect(presentation.status == .loading)
        expect(presentation.beginDismissal() == nil)
    }

    func testReceiptCancelledStoreWriteLeavesFileUntouched() async throws {
        let fixture = ReceiptFixture()
        defer { fixture.remove() }
        let store = StudyReceiptStore(url: fixture.url)
        let command = try await StudyReceiptWrite.dismissal(generation: UUID(), expecting: requireExpectedReceiptRevision(store.read()))
        let cancelled = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return await store.write(command)
        }
        await expect(cancelled.value == .cancelled)
        guard case .missing = await store.read() else { fail("Cancelled write changed storage"); return }
        expect(!FileManager.default.fileExists(atPath: fixture.url.path))
        var presentation = StudyReceiptPresentation()
        let load = presentation.beginLoad()
        await presentation.completeLoad(store.read(), for: load)
        let pending = try requireExpectedModelValue(presentation.beginDismissal())
        expect(presentation.completeWrite(.cancelled, for: pending.operation) == .none)
        expect(presentation.status == .cancelledUnknown && presentation.confirmedDismissal == nil)
    }
}
