import SwiftUI

public enum DesignSpacing {
    public static let xSmall: CGFloat = 4
    public static let small: CGFloat = 8
    public static let medium: CGFloat = 12
    public static let standard: CGFloat = 16
    public static let large: CGFloat = 24
    public static let xLarge: CGFloat = 32
}

public enum DesignRadius {
    public static let card: CGFloat = 20
    public static let primaryAction: CGFloat = 16
}

/// Native text styles adapt to the user's Dynamic Type and accessibility settings.
public enum DesignTypography {
    public static var title: Font { .title }
    public static var title2: Font { .title2 }
    public static var headline: Font { .headline }
    public static var body: Font { .body }
    public static var callout: Font { .callout }
    public static var caption: Font { .caption }
    public static var timer: Font { .system(.title, design: .rounded).monospacedDigit() }
}
