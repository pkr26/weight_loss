import DomainTypes
import Foundation
import NutritionDomain
import XCTest

final class IndependentMealTotalsTests: XCTestCase {
    func testUnknownAndKnownZeroSeparateInEveryComponentOrder() throws {
        let unknown = try component("synthetic unspecified", serving: "2.75", nutrients: XCTUnwrap(ManualNutrients()))
        let measured = try component("synthetic known zero", serving: "1.25",
                                     nutrients: XCTUnwrap(ManualNutrients(energy: quantity("0"), protein: quantity("0"))))
        let givenFat = try component("synthetic fat only", serving: "0.875",
                                     nutrients: XCTUnwrap(ManualNutrients(fat: quantity("1.000001"))))
        for order in [[unknown, measured, givenFat], [givenFat, measured, unknown], [measured, givenFat, unknown]] {
            let composition = try ManualMealComposition(components: order)
            let totals = try composition.totals()
            XCTAssertEqual(totals.energy, .partial(try quantity("0")))
            XCTAssertEqual(totals.protein, .partial(try quantity("0")))
            XCTAssertEqual(totals.carbohydrates, .missing)
            XCTAssertEqual(totals.fat, .partial(try quantity("1.000001")))
            XCTAssertEqual(composition.components, order)
        }
        let absent = try ManualMealComposition(components: [unknown]).totals()
        XCTAssertEqual(absent.energy, .missing)
        XCTAssertEqual(absent.protein, .missing)
        XCTAssertEqual(absent.carbohydrates, .missing)
        XCTAssertEqual(absent.fat, .missing)
    }

    func testPortionAmountsAreSummedWithoutScalingAndEnergyIsNotDerived() throws {
        let initial = try component("synthetic measured macros", serving: "0.125",
                                    nutrients: XCTUnwrap(ManualNutrients(protein: quantity("9.000001"),
                                                                       carbohydrates: quantity("12.25"),
                                                                       fat: quantity("18"))))
        let other = try component("synthetic declared energy", serving: "3.75",
                                  nutrients: XCTUnwrap(ManualNutrients(energy: quantity("1.000001"),
                                                                      protein: quantity("3"), carbohydrates: quantity("0"),
                                                                      fat: quantity("0"))))
        let initialTotals = try ManualMealComposition(components: [initial]).totals()
        XCTAssertEqual(initialTotals.energy, .missing)
        let paired = try ManualMealComposition(components: [initial, other]).totals()
        XCTAssertEqual(paired.energy, .partial(try quantity("1.000001")))
        XCTAssertEqual(paired.protein, .complete(try quantity("12.000001")))
        XCTAssertEqual(paired.carbohydrates, .complete(try quantity("12.25")))
        XCTAssertEqual(paired.fat, .complete(try quantity("18")))
    }

    func testSameIdentityWithDifferentEnteredValuesIsRejected() throws {
        let shared = try XCTUnwrap(RecordID(rawValue: UUID()))
        let first = try component("synthetic original", serving: "1", nutrients: XCTUnwrap(ManualNutrients()), id: shared)
        let changed = try component("synthetic edited amount", serving: "2",
                                    nutrients: XCTUnwrap(ManualNutrients(energy: quantity("4"))), id: shared)
        XCTAssertNotEqual(first, changed)
        XCTAssertThrowsError(try ManualMealComposition(components: [first, changed])) {
            XCTAssertEqual($0 as? ManualMealCompositionError, .duplicateComponent)
        }
    }

    func testFatExactLimitAndOverflowDoNotChangeComponentAmounts() throws {
        let first = try component("synthetic largest", serving: "1",
                                  nutrients: XCTUnwrap(ManualNutrients(energy: quantity("1"),
                                                                      fat: quantity("99999999999999.999998"))))
        let second = try component("synthetic fractional", serving: "1.000001",
                                   nutrients: XCTUnwrap(ManualNutrients(energy: quantity("1"), fat: quantity("0.000001"))))
        let limit = try ManualMealComposition(components: [first, second]).totals()
        XCTAssertEqual(limit.fat, .complete(try quantity("99999999999999.999999")))
        XCTAssertEqual(limit.energy, .complete(try quantity("2")))
        let remainder = try component("synthetic extra", serving: "1",
                                      nutrients: XCTUnwrap(ManualNutrients(energy: quantity("1"), fat: quantity("0.000001"))))
        let inputs = [first, second, remainder]
        let tooHigh = try ManualMealComposition(components: inputs)
        XCTAssertThrowsError(try tooHigh.totals()) {
            XCTAssertEqual($0 as? ManualMealCompositionError, .totalOutOfRange)
        }
        XCTAssertEqual(tooHigh.components, inputs)
    }

    private func component(_ name: String, serving: String, nutrients: ManualNutrients, id: RecordID? = nil) throws -> ManualMealComponent {
        try XCTUnwrap(ManualMealComponent(id: id ?? XCTUnwrap(RecordID(rawValue: UUID())), name: name,
                                         servings: quantity(serving), nutrients: nutrients))
    }

    private func quantity<D: QuantityDimension>(_ text: String) throws -> Quantity<D> {
        try XCTUnwrap(Quantity(decimalString: text))
    }
}
