import DomainTypes
import Foundation
import NutritionDomain
import XCTest
@testable import FoodFeature

final class FoodDraftTests: XCTestCase {
    func testPreviewPreservesEnteredAmountWithoutServingScaling() throws {
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Oats", servings: "1,5", energy: "0", protein: "3,125")]

        let totals = try draft.totals(locale: Locale(identifier: "fr_FR"))

        XCTAssertEqual(totals.energy, .complete(try XCTUnwrap(Quantity(decimalString: "0"))))
        XCTAssertEqual(totals.protein, .complete(try XCTUnwrap(Quantity(decimalString: "3.125"))))
        XCTAssertEqual(totals.fat, .missing)
    }

    func testPreviewSummarizesOnlyKnownAmountsAndUpdatesAfterRemoval() throws {
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Soup", energy: "100.000001"), FoodDraftItem(name: "Bread")]
        let locale = Locale(identifier: "en_US")

        XCTAssertEqual(try draft.totals(locale: locale).energy,
                       .partial(try XCTUnwrap(Quantity(decimalString: "100.000001"))))
        draft.items.removeLast()
        XCTAssertEqual(try draft.totals(locale: locale).energy,
                       .complete(try XCTUnwrap(Quantity(decimalString: "100.000001"))))
        draft.items.removeAll()
        XCTAssertEqual(try draft.totals(locale: locale).energy, .missing)
    }

    func testInvalidAmountsDoNotBecomeUnknown() throws {
        for input in ["-1", "1,000", "1e2", "1.1234567", "100000000000000", "3 g", "1."] {
            var draft = FoodDraft()
            draft.items = [FoodDraftItem(name: "Soup", fat: input)]
            XCTAssertThrowsError(try draft.totals(locale: Locale(identifier: "en_US")), input) {
                XCTAssertEqual($0 as? FoodDraftError, .invalidAmount(.fat, 1))
            }
        }
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Soup", energy: "1.5")]
        XCTAssertThrowsError(try draft.totals(locale: Locale(identifier: "fr_FR"))) {
            XCTAssertEqual($0 as? FoodDraftError, .invalidAmount(.energy, 1))
        }
    }

    func testMissingNameAndZeroServingsIdentifyTheInvalidItem() throws {
        var draft = FoodDraft()
        draft.items = [FoodDraftItem(name: "Tea"), FoodDraftItem(name: " ")]
        let locale = Locale(identifier: "en_US")
        XCTAssertThrowsError(try draft.totals(locale: locale)) {
            XCTAssertEqual($0 as? FoodDraftError, .missingName(2))
        }
        draft.items[1].name = "Fruit"
        draft.items[1].servings = "0"
        XCTAssertThrowsError(try draft.totals(locale: locale)) {
            XCTAssertEqual($0 as? FoodDraftError, .invalidAmount(.servings, 2))
        }
    }
}
