import SwiftUI

struct GuestPrivacyView: View {
    var body: some View {
        Form {
            Section("Account") {
                statusRow("Account status", value: "Guest", id: "privacy.account")
            }

            Section {
                statusRow("Cloud sync", value: "Unavailable", id: "privacy.cloudSync")
                statusRow("Cloud AI", value: "Unavailable", id: "privacy.cloudAI")
                statusRow("Cloud photo processing", value: "Unavailable", id: "privacy.cloudPhotos")
                statusRow("Private sharing", value: "Unavailable", id: "privacy.privateSharing")
            } header: {
                Text("Optional cloud services")
            } footer: {
                Text("Cloud services require an account and separate permission for each purpose. Cloud photo processing also requires cloud AI permission.")
            }
        }
        .navigationTitle("Account & privacy")
    }

    private func statusRow(_ title: LocalizedStringKey, value: LocalizedStringKey, id: String) -> some View {
        LabeledContent {
            Text(value)
        } label: {
            Text(title)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text(title))
        .accessibilityValue(Text(value))
        .accessibilityIdentifier(id)
    }
}
