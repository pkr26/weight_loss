import DomainTypes
import Foundation
import NutritionDomain
import XCTest
@testable import FoodFeature

final class IndependentFoodDraftTests: XCTestCase {
    func testLocalizedDigitsAndFractionDoNotAlterConsumedNutrients() throws {
        let locale = Locale(identifier: "ar_EG@numbers=arab")
        XCTAssertEqual(locale.decimalSeparator, "٫")
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Synthetic dish", servings: "٢٫٥", energy: "١٢٫٣٤٥٦٧٨",
                                    protein: "٠", carbohydrates: " \n", fat: "٫٥")]
        let totals = try draft.totals(locale: locale)
        XCTAssertEqual(totals.energy, .complete(try XCTUnwrap(Quantity(decimalString: "12.345678"))))
        XCTAssertEqual(totals.protein, .complete(try XCTUnwrap(Quantity(decimalString: "0"))))
        XCTAssertEqual(totals.carbohydrates, .missing)
        XCTAssertEqual(totals.fat, .complete(try XCTUnwrap(Quantity(decimalString: "0.5"))))
        XCTAssertEqual(draft.items[0].servings, "٢٫٥")
    }

    func testExplicitLocaleControlsSeparatorAndRejectsGroupedAndNondecimalDigits() throws {
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Synthetic tea", energy: "0"),
                       FoodDraftItem(name: "Synthetic oats", energy: "1,234")]
        let french = Locale(identifier: "fr_FR")
        XCTAssertEqual(try draft.totals(locale: french).energy,
                       .complete(try XCTUnwrap(Quantity(decimalString: "1.234"))))
        XCTAssertThrowsError(try draft.totals(locale: Locale(identifier: "en_US"))) {
            XCTAssertEqual($0 as? FoodDraftError, .invalidAmount(.energy, 2))
        }
        for invalid in ["1\u{202F}000,5", "1\u{00A0}000,5", "1,,2", "⁵"] {
            draft.items[1].energy = invalid
            XCTAssertThrowsError(try draft.totals(locale: french)) {
                XCTAssertEqual($0 as? FoodDraftError, .invalidAmount(.energy, 2))
            }
        }
        draft.items[1].energy = " \t"
        XCTAssertEqual(try draft.totals(locale: french).energy,
                       .partial(try XCTUnwrap(Quantity(decimalString: "0"))))
    }

    func testPreviewOverflowPreservesDraftAndRecomputesAfterCorrection() throws {
        let locale = Locale(identifier: "en_US")
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Synthetic A", protein: "99999999999999.999999"),
                       FoodDraftItem(name: "Synthetic B", protein: "0.000001")]
        let initial = draft
        XCTAssertThrowsError(try draft.totals(locale: locale)) {
            XCTAssertEqual($0 as? FoodDraftError, .totalOutOfRange)
        }
        XCTAssertEqual(draft, initial)
        draft.items[1].protein = "0"
        XCTAssertEqual(try draft.totals(locale: locale).protein,
                       .complete(try XCTUnwrap(Quantity(decimalString: "99999999999999.999999"))))
    }
}
