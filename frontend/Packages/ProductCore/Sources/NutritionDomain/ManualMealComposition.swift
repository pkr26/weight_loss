import DomainTypes
import Foundation

public enum ServingCount: QuantityDimension {
    public static let canonicalUnit = CanonicalUnit.count
}

/// User-entered quantities for the consumed portion.
public struct ManualNutrients: Equatable, Sendable {
    public let energy: Quantity<QuantityDimensions.Energy>?
    public let protein: Quantity<QuantityDimensions.NutrientMass>?
    public let carbohydrates: Quantity<QuantityDimensions.NutrientMass>?
    public let fat: Quantity<QuantityDimensions.NutrientMass>?

    public init?(energy: Quantity<QuantityDimensions.Energy>? = nil,
                 protein: Quantity<QuantityDimensions.NutrientMass>? = nil,
                 carbohydrates: Quantity<QuantityDimensions.NutrientMass>? = nil,
                 fat: Quantity<QuantityDimensions.NutrientMass>? = nil) {
        guard [energy?.value, protein?.value, carbohydrates?.value, fat?.value]
            .compactMap({ $0 }).allSatisfy({ $0 >= 0 }) else { return nil }
        self.energy = energy
        self.protein = protein
        self.carbohydrates = carbohydrates
        self.fat = fat
    }
}

public struct ManualMealComponent: Equatable, Sendable {
    public let id: RecordID
    public let name: String
    public let servings: Quantity<ServingCount>
    public let nutrients: ManualNutrients

    public init?(id: RecordID, name: String, servings: Quantity<ServingCount>, nutrients: ManualNutrients) {
        guard !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, servings.value > 0 else { return nil }
        self.id = id
        self.name = name
        self.servings = servings
        self.nutrients = nutrients
    }
}

public enum ManualNutrientTotal<Dimension: QuantityDimension>: Equatable, Sendable {
    case missing
    case partial(Quantity<Dimension>)
    case complete(Quantity<Dimension>)
}

public struct ManualMealTotals: Equatable, Sendable {
    public let energy: ManualNutrientTotal<QuantityDimensions.Energy>
    public let protein: ManualNutrientTotal<QuantityDimensions.NutrientMass>
    public let carbohydrates: ManualNutrientTotal<QuantityDimensions.NutrientMass>
    public let fat: ManualNutrientTotal<QuantityDimensions.NutrientMass>
}

public enum ManualMealCompositionError: Error, Equatable, Sendable {
    case duplicateComponent, totalOutOfRange
}

public struct ManualMealComposition: Equatable, Sendable {
    public let components: [ManualMealComponent]

    public init(components: [ManualMealComponent] = []) throws {
        guard Set(components.map(\.id)).count == components.count else {
            throw ManualMealCompositionError.duplicateComponent
        }
        self.components = components
    }

    public func totals() throws -> ManualMealTotals {
        try ManualMealTotals(energy: sum(\.energy), protein: sum(\.protein),
                             carbohydrates: sum(\.carbohydrates), fat: sum(\.fat))
    }

    private func sum<Dimension: QuantityDimension>(
        _ nutrient: KeyPath<ManualNutrients, Quantity<Dimension>?>
    ) throws -> ManualNutrientTotal<Dimension> {
        var knownCount = 0
        var total: Quantity<Dimension>?
        for component in components {
            guard let value = component.nutrients[keyPath: nutrient] else { continue }
            knownCount += 1
            if let previous = total {
                guard let added = previous.adding(value) else { throw ManualMealCompositionError.totalOutOfRange }
                total = added
            } else {
                total = value
            }
        }
        guard let total else { return .missing }
        return knownCount == components.count ? .complete(total) : .partial(total)
    }
}
