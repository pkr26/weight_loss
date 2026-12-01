import SwiftUI

public enum DesignAppearance: Sendable {
    case light, dark

    public init(_ scheme: ColorScheme) {
        self = scheme == .dark ? .dark : .light
    }
}

/// An opaque sRGB color. Contrast calculations do not account for overlays or materials.
public struct SRGBColor: Equatable, Sendable {
    public let red: UInt8
    public let green: UInt8
    public let blue: UInt8

    public init(red: UInt8, green: UInt8, blue: UInt8) {
        self.red = red
        self.green = green
        self.blue = blue
    }

    public var color: Color {
        Color(.sRGB, red: Double(red) / 255, green: Double(green) / 255, blue: Double(blue) / 255, opacity: 1)
    }

    public var relativeLuminance: Double {
        func linear(_ component: UInt8) -> Double {
            let value = Double(component) / 255
            return value <= 0.04045 ? value / 12.92 : pow((value + 0.055) / 1.055, 2.4)
        }
        return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)
    }

    public func contrastRatio(with other: SRGBColor) -> Double {
        let lighter = max(relativeLuminance, other.relativeLuminance)
        let darker = min(relativeLuminance, other.relativeLuminance)
        return (lighter + 0.05) / (darker + 0.05)
    }
}

/// Proposed original starter colors. Decorative tokens do not communicate state on their own.
public enum DesignColor: CaseIterable, Sendable {
    case background, surface, textPrimary, textSecondary, separator
    case accent, onAccent, accentSubtle, awardBronze, awardGold, awardSurface

    public func swatch(for appearance: DesignAppearance) -> SRGBColor {
        let hex: UInt32
        switch (self, appearance) {
        case (.background, .light): hex = 0xF4F5EE
        case (.background, .dark): hex = 0x14201A
        case (.surface, .light): hex = 0xFFFFFF
        case (.surface, .dark): hex = 0x1F2D25
        case (.textPrimary, .light): hex = 0x213C2D
        case (.textPrimary, .dark): hex = 0xEDF3E9
        case (.textSecondary, .light): hex = 0x596B5F
        case (.textSecondary, .dark): hex = 0xB3C3B5
        case (.separator, .light): hex = 0xDCE4D8
        case (.separator, .dark): hex = 0x3A4A3D
        case (.accent, .light): hex = 0x285B40
        case (.accent, .dark): hex = 0xC6E2AB
        case (.onAccent, .light): hex = 0xFFFFFF
        case (.onAccent, .dark): hex = 0x19321F
        case (.accentSubtle, .light): hex = 0xE5EDDB
        case (.accentSubtle, .dark): hex = 0x2C432E
        case (.awardBronze, .light): hex = 0x9C592D
        case (.awardBronze, .dark): hex = 0xE4A777
        case (.awardGold, .light): hex = 0xF4D492
        case (.awardGold, .dark): hex = 0x8C6836
        case (.awardSurface, .light): hex = 0xFFF1CE
        case (.awardSurface, .dark): hex = 0x513E24
        }
        return SRGBColor(red: UInt8((hex >> 16) & 0xff), green: UInt8((hex >> 8) & 0xff), blue: UInt8(hex & 0xff))
    }

    public func color(for scheme: ColorScheme) -> Color {
        swatch(for: DesignAppearance(scheme)).color
    }
}
