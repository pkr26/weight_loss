import XCTest
@testable import DesignSystem

final class DesignColorTests: XCTestCase {
    func testKnownLuminanceAndContrastExamples() {
        let black = SRGBColor(red: 0, green: 0, blue: 0)
        let white = SRGBColor(red: 255, green: 255, blue: 255)
        XCTAssertEqual(black.relativeLuminance, 0, accuracy: 0.000_001)
        XCTAssertEqual(white.relativeLuminance, 1, accuracy: 0.000_001)
        XCTAssertEqual(black.contrastRatio(with: white), 21, accuracy: 0.000_001)
        XCTAssertEqual(white.contrastRatio(with: black), 21, accuracy: 0.000_001)
    }

    func testPreviewTextPairingsMeetProposedNormalTextTarget() {
        let pairings: [(DesignColor, DesignColor, Double, Double)] = [
            (.textPrimary, .background, 10.945, 14.863),
            (.textSecondary, .background, 5.183, 9.103),
            (.textPrimary, .surface, 12.008, 12.735),
            (.textSecondary, .surface, 5.686, 7.800),
            (.onAccent, .accent, 7.893, 9.798),
            (.textPrimary, .accentSubtle, 9.988, 9.540),
            (.textSecondary, .accentSubtle, 4.730, 5.843)
        ]
        for (foreground, background, light, dark) in pairings {
            for (appearance, expected) in [(DesignAppearance.light, light), (.dark, dark)] {
                let ratio = foreground.swatch(for: appearance).contrastRatio(with: background.swatch(for: appearance))
                XCTAssertEqual(ratio, expected, accuracy: 0.002, "\(foreground) on \(background), \(appearance)")
                XCTAssertGreaterThanOrEqual(ratio, 4.5, "\(foreground) on \(background), \(appearance)")
            }
        }
    }

    func testSpacingAndRadiiMatchProposedScale() {
        XCTAssertEqual([DesignSpacing.xSmall, DesignSpacing.small, DesignSpacing.medium,
                        DesignSpacing.standard, DesignSpacing.large, DesignSpacing.xLarge], [4, 8, 12, 16, 24, 32])
        XCTAssertEqual(DesignRadius.card, 20)
        XCTAssertEqual(DesignRadius.primaryAction, 16)
    }
}
