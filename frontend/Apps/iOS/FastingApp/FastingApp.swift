import DesignSystem
import Foundation
import SwiftUI

struct AppLinkDelivery: Equatable {
    // Consecutive deliveries of one URL still represent different events.
    let id = UUID()
    let link: AppLink
}

@main
struct FastingApp: App {
    @State private var pendingLink: AppLinkDelivery?

    init() {
        #if DEBUG
        if ProcessInfo.processInfo.environment["FASTING_UI_TEST_RESET_WELCOME"] == "1" {
            UserDefaults.standard.removeObject(forKey: "welcomeAcknowledged.v1")
        }
        #endif
    }

    var body: some Scene {
        WindowGroup {
            WelcomeRootView(pendingLink: $pendingLink)
                .environment(\.appClock, SystemClock())
                .onOpenURL { url in
                    if let link = AppLink(url: url) {
                        pendingLink = AppLinkDelivery(link: link)
                    }
                }
        }
    }
}

private struct WelcomeRootView: View {
    @AppStorage("welcomeAcknowledged.v1") private var welcomeAcknowledged = false
    @Environment(\.colorScheme) private var colorScheme
    @Binding var pendingLink: AppLinkDelivery?

    var body: some View {
        if welcomeAcknowledged {
            AppShellView(pendingLink: $pendingLink)
        } else {
            ScrollView {
                VStack(alignment: .leading, spacing: DesignSpacing.large) {
                    VStack(alignment: .leading, spacing: DesignSpacing.standard) {
                        Text("Welcome to Fasting & Food")
                            .font(DesignTypography.title)
                            .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                            .accessibilityAddTraits(.isHeader)
                            .accessibilityIdentifier("welcome.title")

                        Text("A calm place to begin.")
                            .font(DesignTypography.headline)
                            .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))

                        Text("Continue without an account. No health information is requested here.")
                            .font(DesignTypography.body)
                            .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))

                        Text("Daily tracking, learning, and progress are being built.")
                            .font(DesignTypography.body)
                            .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)

                    Button {
                        welcomeAcknowledged = true
                    } label: {
                        Text("Continue as guest")
                            .font(DesignTypography.headline)
                            .foregroundStyle(DesignColor.onAccent.color(for: colorScheme))
                            .multilineTextAlignment(.center)
                            .frame(maxWidth: .infinity, minHeight: 52)
                            .padding(.horizontal, DesignSpacing.standard)
                            .padding(.vertical, DesignSpacing.small)
                            .background(DesignColor.accent.color(for: colorScheme),
                                        in: RoundedRectangle(cornerRadius: DesignRadius.primaryAction))
                    }
                    .accessibilityIdentifier("welcome.continueAsGuest")
                }
                .padding(DesignSpacing.large)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .background(DesignColor.background.color(for: colorScheme))
        }
    }
}

#Preview {
    WelcomeRootView(pendingLink: .constant(nil))
}
