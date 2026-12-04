import DomainTypes
import Foundation
import NutritionDomain

struct FoodDraftItem: Equatable, Identifiable {
    let id = UUID()
    var name = ""
    var servings = "1"
    var energy = ""
    var protein = ""
    var carbohydrates = ""
    var fat = ""
}

public struct FoodDraft: Equatable {
    var note = ""
    var items: [FoodDraftItem] = []

    public init() {}

    var isEmpty: Bool { note.isEmpty && items.isEmpty }

    func totals(locale: Locale) throws -> ManualMealTotals {
        let components = try items.enumerated().map { index, item in
            try component(for: item, number: index + 1, locale: locale)
        }
        do {
            return try ManualMealComposition(components: components).totals()
        } catch {
            throw FoodDraftError.totalOutOfRange
        }
    }

    private func component(for item: FoodDraftItem, number: Int, locale: Locale) throws -> ManualMealComponent {
        guard !item.name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw FoodDraftError.missingName(number)
        }
        let servings: Quantity<ServingCount>? = try amount(item.servings, field: .servings, item: number, locale: locale)
        guard let servings, servings.value > 0 else { throw FoodDraftError.invalidAmount(.servings, number) }

        let nutrients = try ManualNutrients(
            energy: amount(item.energy, field: .energy, item: number, locale: locale),
            protein: amount(item.protein, field: .protein, item: number, locale: locale),
            carbohydrates: amount(item.carbohydrates, field: .carbohydrates, item: number, locale: locale),
            fat: amount(item.fat, field: .fat, item: number, locale: locale)
        )
        guard let nutrients, let id = RecordID(rawValue: item.id),
              let component = ManualMealComponent(id: id, name: item.name, servings: servings, nutrients: nutrients) else {
            throw FoodDraftError.totalOutOfRange
        }
        return component
    }

    private func amount<Dimension: QuantityDimension>(_ text: String, field: FoodDraftField, item: Int,
                                                       locale: Locale) throws -> Quantity<Dimension>? {
        let input = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !input.isEmpty else { return nil }
        let parts = input.components(separatedBy: locale.decimalSeparator ?? ".")
        guard parts.count <= 2 else { throw FoodDraftError.invalidAmount(field, item) }
        let digits = try parts.enumerated().map { index, part in
            if part.isEmpty && index == 0 && parts.count == 2 { return "0" }
            guard !part.isEmpty else { throw FoodDraftError.invalidAmount(field, item) }
            return try part.map { character in
                guard character.unicodeScalars.count == 1,
                      character.unicodeScalars.first?.properties.generalCategory == .decimalNumber,
                      let digit = character.wholeNumberValue, (0...9).contains(digit) else {
                    throw FoodDraftError.invalidAmount(field, item)
                }
                return String(digit)
            }.joined()
        }
        guard let quantity = Quantity<Dimension>(decimalString: digits.joined(separator: ".")) else {
            throw FoodDraftError.invalidAmount(field, item)
        }
        return quantity
    }
}

enum FoodDraftField: String, Equatable {
    case servings, energy, protein, carbohydrates, fat
}

enum FoodDraftError: Error, Equatable {
    case missingName(Int)
    case invalidAmount(FoodDraftField, Int)
    case totalOutOfRange

    var message: String {
        switch self {
        case .missingName(let item): "Enter a name for food item \(item)."
        case .invalidAmount(.servings, let item): "Enter a positive serving amount for food item \(item)."
        case .invalidAmount(let field, let item): "Enter a valid \(field.rawValue) amount for food item \(item)."
        case .totalOutOfRange: "The nutrient totals are outside the supported range. Check the amounts."
        }
    }
}
