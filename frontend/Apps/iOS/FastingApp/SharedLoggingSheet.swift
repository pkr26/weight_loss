import FoodFeature
import SwiftUI

enum LoggingDestination: Hashable {
    case foodDraft
}

struct SharedLoggingSheet: View {
    let opensFoodDirectly: Bool
    @Binding var path: [LoggingDestination]
    @Binding var foodDraft: FoodDraft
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
