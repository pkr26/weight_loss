import SwiftUI
import WidgetKit

private struct WelcomeEntry: TimelineEntry {
    let date: Date
}

private struct WelcomeProvider: TimelineProvider {
    func placeholder(in context: Context) -> WelcomeEntry {
        WelcomeEntry(date: Date())
    }

    func getSnapshot(in context: Context, completion: @escaping (WelcomeEntry) -> Void) {
        completion(WelcomeEntry(date: Date()))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<WelcomeEntry>) -> Void) {
        completion(Timeline(entries: [WelcomeEntry(date: Date())], policy: .never))
    }
}

private struct WelcomeWidgetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Label("Log food", systemImage: "fork.knife")
                .font(.headline)
            Text("Fasting & Food")
                .font(.subheadline)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        .containerBackground(.fill.tertiary, for: .widget)
        .widgetURL(AppLink.foodDraftURL)
    }
}

@main
struct FastingWidgets: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "FastingWelcome", provider: WelcomeProvider()) { _ in
            WelcomeWidgetView()
        }
        .configurationDisplayName("Log Food")
        .description("Open a Food draft from your Home Screen.")
        .supportedFamilies([.systemSmall])
    }
}
