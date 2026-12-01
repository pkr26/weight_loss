import Foundation
import ProtectedLocalStore
import SwiftUI

private struct LifecycleProbeFailure: Error {}

@main
struct ProtectedStoreLifecycleApp: App {
    var body: some Scene {
        WindowGroup { LifecycleView() }
    }
}

private struct LifecycleView: View {
    @State private var state = "idle"
    @State private var handle: ProtectedFixtureStore?
    private let directory = FileManager.default.temporaryDirectory.appendingPathComponent("synthetic-lifecycle", isDirectory: true)

    var body: some View {
        VStack {
            Text(state).accessibilityIdentifier("state")
            Button("Write synthetic") {
                Task {
                    do {
                        let opened = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
                        try await opened.writeSyntheticFixture(sequence: 137)
                        handle = opened
                        state = "saved"
                    } catch { state = "error-write" }
                }
            }.accessibilityIdentifier("write")
            Button("Release handle") {
                handle = nil
                state = "released"
            }.accessibilityIdentifier("release")
            Button("Reopen synthetic") {
                Task {
                    do {
                        let opened = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
                        let values = try await opened.readSyntheticFixtureSequences()
                        handle = opened
                        state = values == [137] ? "reopened-137" : "unexpected-values"
                    } catch ProtectedFixtureStoreError.busy { state = "busy" }
                    catch { state = "error-reopen" }
                }
            }.accessibilityIdentifier("reopen")
            Button("Inject late failure") {
                Task {
                    let marker = directory.deletingLastPathComponent().appendingPathComponent("lifecycle-preflight-observed")
                    let canonicalDirectory = directory.resolvingSymlinksInPath().path
                    do {
                        _ = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { url in
                            if url.lastPathComponent.hasPrefix(".schema-preflight-") {
                                try Data().write(to: marker)
                            } else if url.path == canonicalDirectory && FileManager.default.fileExists(atPath: marker.path) {
                                throw LifecycleProbeFailure()
                            }
                        })
                        state = "unexpected-open"
                    } catch ProtectedFixtureStoreError.unavailable { state = "late-failed" }
                    catch { state = "unexpected-failure" }
                }
            }.accessibilityIdentifier("late-failure")
        }
    }
}
