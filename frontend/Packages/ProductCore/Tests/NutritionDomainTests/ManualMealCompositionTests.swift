import DomainTypes
import Foundation
import NutritionDomain
import XCTest

final class ManualMealCompositionTests: XCTestCase {
    func testPerNutrientTotalsDistinguishMissingZeroPartialAndComplete() throws {
        let first = try component(nutrients: XCTUnwrap(ManualNutrients(protein: quantity("0"),
                                                                     carbohydrates: quantity("2.125001"))))
        let second = try component(nutrients: XCTUnwrap(ManualNutrients(energy: quantity("120.5"),
                                                                      carbohydrates: quantity("0.2"))))
        let totals = try ManualMealComposition(components: [first, second]).totals()
        XCTAssertEqual(totals.energy, .partial(try quantity("120.5")))
        XCTAssertEqual(totals.protein, .partial(try quantity("0")))
        XCTAssertEqual(totals.carbohydrates, .complete(try quantity("2.325001")))
        XCTAssertEqual(totals.fat, .missing)
        XCTAssertEqual(try ManualMealComposition().totals().energy, .missing)
    }

    func testEnteredEnergyRemainsIndependentOfMacrosAndServingCount() throws {
        let portion = try quantity("1.5") as Quantity<ServingCount>
        let nutrients = try XCTUnwrap(ManualNutrients(energy: quantity("0"), protein: quantity("4")))
        let entered = try component(servings: portion, nutrients: nutrients)
        let composition = try ManualMealComposition(components: [entered])
        XCTAssertEqual(composition.components, [entered])
        XCTAssertEqual(entered.servings, portion)
        XCTAssertEqual(try composition.totals().energy, .complete(try quantity("0")))
        XCTAssertEqual(try composition.totals().protein, .complete(try quantity("4")))
    }

    func testInvalidAmountsAndDuplicateIdentityAreRejected() throws {
        XCTAssertNil(ManualNutrients(energy: try quantity("-0.000001")))
        XCTAssertNil(ManualNutrients(fat: try quantity("-1")))
        let emptyNutrients = try XCTUnwrap(ManualNutrients())
        let entry = try component(nutrients: emptyNutrients)
        XCTAssertNil(ManualMealComponent(id: entry.id, name: "Sample", servings: try quantity("0"), nutrients: emptyNutrients))
        XCTAssertNil(ManualMealComponent(id: entry.id, name: "  \n", servings: try quantity("1"), nutrients: emptyNutrients))
        XCTAssertThrowsError(try ManualMealComposition(components: [entry, entry])) {
            XCTAssertEqual($0 as? ManualMealCompositionError, .duplicateComponent)
        }
    }

    func testTotalOverflowThrowsWithoutReplacingTheInputs() throws {
        let components = try ["99999999999999.999999", "0.000001"].map { value in
            try component(nutrients: XCTUnwrap(ManualNutrients(energy: quantity(value))))
        }
        let composition = try ManualMealComposition(components: components)
        XCTAssertThrowsError(try composition.totals()) {
            XCTAssertEqual($0 as? ManualMealCompositionError, .totalOutOfRange)
        }
        XCTAssertEqual(composition.components, components)
    }

    private func component(servings: Quantity<ServingCount>? = nil, nutrients: ManualNutrients) throws -> ManualMealComponent {
        try XCTUnwrap(ManualMealComponent(id: XCTUnwrap(RecordID(rawValue: UUID())), name: "Sample portion",
                                          servings: servings ?? quantity("1"), nutrients: nutrients))
    }

    private func quantity<Dimension: QuantityDimension>(_ text: String) throws -> Quantity<Dimension> {
        try XCTUnwrap(Quantity(decimalString: text))
    }
}
