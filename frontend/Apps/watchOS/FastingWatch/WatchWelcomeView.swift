import SwiftUI

struct WatchWelcomeView: View {
    var body: some View {
        ScrollView {
            VStack(spacing: 8) {
                Image(systemName: "leaf")
                    .font(.title2)
                    .accessibilityHidden(true)
                Text("Welcome")
                    .font(.headline)
                Text("More features coming soon.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            .multilineTextAlignment(.center)
            .frame(maxWidth: .infinity)
            .padding()
        }
    }
}

#Preview {
    WatchWelcomeView()
}
