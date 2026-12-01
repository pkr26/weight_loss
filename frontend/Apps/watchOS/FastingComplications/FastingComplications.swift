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

private struct WelcomeComplicationView: View {
    var body: some View {
        Image(systemName: "leaf")
            .accessibilityLabel("Open Fasting & Food")
            .containerBackground(.clear, for: .widget)
    }
}

@main
struct FastingComplications: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "FastingWatchWelcome", provider: WelcomeProvider()) { _ in
            WelcomeComplicationView()
        }
        .configurationDisplayName("Fasting & Food")
        .description("Open Fasting & Food from your watch face.")
        .supportedFamilies([.accessoryCircular])
    }
}
