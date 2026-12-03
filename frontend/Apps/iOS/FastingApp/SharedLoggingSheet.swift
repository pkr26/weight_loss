import SwiftUI

enum LoggingDestination: Hashable {
    case foodDraft
}

struct SharedLoggingSheet: View {
    let opensFoodDirectly: Bool
    @Binding var path: [LoggingDestination]
    @Binding var foodDraft: String
    let close: () -> Void

    var body: some View {
        NavigationStack(path: $path) {
            if opensFoodDirectly {
                FoodDraftEditor(draft: $foodDraft, close: close)
            } else {
                List {
                    NavigationLink(value: LoggingDestination.foodDraft) {
                        Label("Food", systemImage: "fork.knife")
                    }
                    .accessibilityIdentifier("logging.food")
                }
                .navigationDestination(for: LoggingDestination.self) { destination in
                    switch destination {
                    case .foodDraft: FoodDraftEditor(draft: $foodDraft, close: close)
                    }
                }
                .navigationTitle("Add")
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("Close", action: close)
                            .accessibilityIdentifier("logging.close")
                    }
                }
            }
        }
    }
}

private struct FoodDraftEditor: View {
    @Environment(\.scenePhase) private var scenePhase
    @Binding var draft: String
    @State private var confirmingDiscard = false
    let close: () -> Void

    var body: some View {
        Form {
            Section {
                if scenePhase == .active {
                    TextField("Describe your meal", text: $draft, axis: .vertical)
                        .lineLimit(3...6)
                        .accessibilityLabel("Meal note")
                        .accessibilityIdentifier("logging.food.note")
                } else {
                    Text("Draft hidden")
                }
            } header: {
                Text("Meal note")
            } footer: {
                Text("This draft is available for this app session. Meal records aren't saved yet.")
            }

            if !draft.isEmpty && scenePhase == .active {
                Button("Discard draft", role: .destructive) { confirmingDiscard = true }
                    .accessibilityIdentifier("logging.food.discard")
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .navigationTitle("Food draft")
        .toolbar {
            ToolbarItem(placement: .confirmationAction) {
                Button("Keep draft", action: close)
                    .accessibilityIdentifier("logging.food.keep")
            }
        }
        .alert("Discard draft?", isPresented: $confirmingDiscard) {
            Button("Discard", role: .destructive) {
                draft = ""
                close()
            }
            Button("Cancel", role: .cancel) { }
        }
    }
}
