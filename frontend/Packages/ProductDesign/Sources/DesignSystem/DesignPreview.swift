import SwiftUI

/// A synthetic token fixture for native previews; it is not a product screen.
struct DesignTokenPreview: View {
    @Environment(\.colorScheme) private var colorScheme

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DesignSpacing.standard) {
                Text("A calm place to begin")
                    .font(DesignTypography.title)
                    .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                Text("A little space for the things that matter today.")
                    .font(DesignTypography.body)
                    .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                VStack(alignment: .leading, spacing: DesignSpacing.small) {
                    Text("Your next step")
                        .font(DesignTypography.headline)
                        .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    Text("This is a visual example, with no saved data.")
                        .font(DesignTypography.callout)
                        .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(DesignSpacing.standard)
                .background(DesignColor.surface.color(for: colorScheme), in: RoundedRectangle(cornerRadius: DesignRadius.card))
                Text("Sample action label")
                    .font(DesignTypography.headline)
                    .foregroundStyle(DesignColor.onAccent.color(for: colorScheme))
                    .padding(DesignSpacing.standard)
                    .frame(maxWidth: .infinity, alignment: .center)
                    .background(DesignColor.accent.color(for: colorScheme), in: RoundedRectangle(cornerRadius: DesignRadius.primaryAction))
                VStack(alignment: .leading, spacing: DesignSpacing.small) {
                    Text("Supportive surface")
                        .font(DesignTypography.headline)
                        .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    Text("Secondary text on the same surface.")
                        .font(DesignTypography.callout)
                        .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(DesignSpacing.standard)
                .background(DesignColor.accentSubtle.color(for: colorScheme), in: RoundedRectangle(cornerRadius: DesignRadius.card))
            }
            .padding(DesignSpacing.large)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
        .background(DesignColor.background.color(for: colorScheme))
    }
}

#Preview("Light") {
    DesignTokenPreview().preferredColorScheme(.light)
}

#Preview("Dark, accessibility text") {
    DesignTokenPreview()
        .preferredColorScheme(.dark)
        .environment(\.dynamicTypeSize, .accessibility3)
}
