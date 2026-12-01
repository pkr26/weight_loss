import DesignSystem
import SwiftUI

private enum AppTab: Hashable {
    case today, explore, me, meds
}

private func makeMedsPreferenceStore() -> any MedsPreferenceStoring {
    #if DEBUG
    switch ProcessInfo.processInfo.environment["FASTING_UI_TEST_PREFERENCE_STORE"] {
    case "synthetic": return SyntheticMedsPreferenceStore(mode: .persistent)
    case "unavailable": return SyntheticMedsPreferenceStore(mode: .unavailable)
    default: break
    }
    #endif
    return ProtectedMedsPreferenceStore()
}

private func removeUnprotectedLegacyPreference() {
    #if DEBUG
    if ["synthetic", "unavailable"].contains(ProcessInfo.processInfo.environment["FASTING_UI_TEST_PREFERENCE_STORE"]) {
        return
    }
    #endif
    UserDefaults.standard.removeObject(forKey: "medsModeEnabled")
}

struct AppShellView: View {
    @Environment(\.colorScheme) private var colorScheme
    @State private var medsPreference = MedsPreferenceModel(store: makeMedsPreferenceStore())
    @State private var selectedTab: AppTab = .today

    var body: some View {
        TabView(selection: $selectedTab) {
            NavigationStack {
                PlaceholderScreen(title: Text("Your daily view"), symbol: "sun.max",
                                  message: Text("Daily tracking is being built."))
                    .navigationTitle("Today")
            }
            .tabItem { Label("Today", systemImage: "sun.max") }
            .tag(AppTab.today)

            NavigationStack {
                PlaceholderScreen(title: Text("Explore"), symbol: "sparkle.magnifyingglass",
                                  message: Text("Learning and challenges are being built."))
                    .navigationTitle("Explore")
            }
            .tabItem { Label("Explore", systemImage: "sparkle.magnifyingglass") }
            .tag(AppTab.explore)

            NavigationStack {
                PlaceholderScreen(title: Text("Your progress"), symbol: "person.crop.circle",
                                  message: Text("History and progress are being built."))
                    .navigationTitle("Me")
                    .toolbar { settingsLink }
            }
            .tabItem { Label("Me", systemImage: "person.crop.circle") }
            .tag(AppTab.me)

            if medsPreference.enabled {
                NavigationStack {
                    PlaceholderScreen(title: Text("Meds"), symbol: "pills",
                                      message: Text("Medication tracking is being built."))
                        .navigationTitle("Meds")
                        .toolbar { settingsLink }
                }
                .tabItem { Label("Meds", systemImage: "pills") }
                .tag(AppTab.meds)
            }
        }
        .tint(DesignColor.accent.color(for: colorScheme))
        .task {
            // The former unprotected preference is discarded, never imported.
            removeUnprotectedLegacyPreference()
            await medsPreference.load()
        }
        .onChange(of: medsPreference.enabled) { _, enabled in
            if !enabled && selectedTab == .meds {
                selectedTab = .today
            }
        }
    }

    @ToolbarContentBuilder
    private var settingsLink: some ToolbarContent {
        ToolbarItem(placement: .primaryAction) {
            NavigationLink {
                SettingsView(medsPreference: medsPreference)
            } label: {
                Label("Settings", systemImage: "gearshape")
            }
            .accessibilityIdentifier("settings.open")
        }
    }
}

private struct PlaceholderScreen: View {
    @Environment(\.colorScheme) private var colorScheme
    let title: Text
    let symbol: String
    let message: Text

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DesignSpacing.large) {
                Image(systemName: symbol)
                    .font(DesignTypography.title2)
                    .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    .padding(DesignSpacing.standard)
                    .background(DesignColor.accentSubtle.color(for: colorScheme),
                                in: RoundedRectangle(cornerRadius: DesignRadius.primaryAction))
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: DesignSpacing.small) {
                    title
                        .font(DesignTypography.title2)
                        .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    message
                        .font(DesignTypography.body)
                        .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(DesignSpacing.large)
            .background(DesignColor.surface.color(for: colorScheme),
                        in: RoundedRectangle(cornerRadius: DesignRadius.card))
            .padding(DesignSpacing.large)
        }
        .background(DesignColor.background.color(for: colorScheme))
    }
}

private struct SettingsView: View {
    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    let medsPreference: MedsPreferenceModel

    private var switchTint: Color {
        if colorScheme == .dark {
            return Color(.sRGB, red: 55.0 / 255, green: 140.0 / 255, blue: 93.0 / 255, opacity: 1)
        }
        return DesignColor.accent.color(for: colorScheme)
    }

    private var statusText: Text {
        switch medsPreference.state {
        case .loading: Text("Loading")
        case .saving: Text("Saving")
        case .unavailable: Text("Unavailable")
        case .ready: medsPreference.enabled ? Text("On") : Text("Off")
        }
    }

    @ViewBuilder
    private var toggleLabel: some View {
        if dynamicTypeSize.isAccessibilitySize {
            VStack(alignment: .leading, spacing: DesignSpacing.xSmall) {
                Text("Meds tab")
                statusText.font(DesignTypography.callout)
                    .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                    .accessibilityHidden(true)
            }
        } else {
            HStack(spacing: DesignSpacing.small) {
                Text("Meds tab")
                Spacer(minLength: DesignSpacing.small)
                statusText.font(DesignTypography.callout)
                    .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                    .accessibilityHidden(true)
            }
        }
    }

    var body: some View {
        Form {
            Section {
                Toggle(isOn: Binding(
                    get: { medsPreference.enabled },
                    set: { value in Task { await medsPreference.change(to: value) } }
                )) {
                    toggleLabel
                }
                    .tint(switchTint)
                    .accessibilityLabel(Text("Meds tab"))
                    .modifier(MedsPreferenceAccessibilityValue(state: medsPreference.state))
                    .accessibilityIdentifier("settings.medsMode")
                    .disabled(medsPreference.state != .ready)
                    .padding(DesignSpacing.medium)
                    .overlay {
                        RoundedRectangle(cornerRadius: DesignRadius.primaryAction)
                            .strokeBorder(DesignColor.textSecondary.color(for: colorScheme), lineWidth: 2)
                    }
                if medsPreference.state == .unavailable {
                    Text("The Meds setting is unavailable. Try again.")
                    Button("Retry") { Task { await medsPreference.load() } }
                }
            } footer: {
                Text("Show the Meds tab. Records and reminders are not available yet.")
            }
        }
        .navigationTitle("Settings")
    }
}

private struct MedsPreferenceAccessibilityValue: ViewModifier {
    let state: MedsPreferenceModel.State

    @ViewBuilder
    func body(content: Content) -> some View {
        switch state {
        case .ready: content
        case .loading: content.accessibilityValue(Text("Loading"))
        case .saving: content.accessibilityValue(Text("Saving"))
        case .unavailable: content.accessibilityValue(Text("Unavailable"))
        }
    }
}

#Preview {
    AppShellView()
}
