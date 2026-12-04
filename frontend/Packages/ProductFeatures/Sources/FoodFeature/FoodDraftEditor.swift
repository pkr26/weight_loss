import DomainTypes
import Foundation
import NutritionDomain
import SwiftUI

public struct FoodDraftEditor: View {
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.locale) private var locale
    @Binding private var draft: FoodDraft
    @State private var confirmingDiscard = false
    @State private var preview: Result<ManualMealTotals, FoodDraftError>?
    private let close: () -> Void

    public init(draft: Binding<FoodDraft>, close: @escaping () -> Void) {
        self._draft = draft
        self.close = close
    }

    public var body: some View {
        Form {
            if scenePhase == .active {
                Section {
                    TextField(localized("food.note.placeholder"), text: $draft.note, axis: .vertical)
                        .lineLimit(3...6)
                        .accessibilityLabel(localized("food.note"))
                        .accessibilityIdentifier("logging.food.note")
                } header: {
                    Text(localized("food.note"))
                } footer: {
                    Text(localized("food.draft.session"))
                }

                ForEach($draft.items) { $item in
                    Section(localized("food.item")) {
                        TextField(localized("food.name"), text: $item.name)
                            .accessibilityIdentifier("logging.food.name")
                        amountField(.servings, text: $item.servings)
                        amountField(.energy, text: $item.energy)
                        amountField(.protein, text: $item.protein)
                        amountField(.carbohydrates, text: $item.carbohydrates)
                        amountField(.fat, text: $item.fat)
                        Button(localized("food.item.remove"), role: .destructive) {
                            let id = item.id
                            draft.items.removeAll { $0.id == id }
                        }
                    }
                }

                Section {
                    Button(localized("food.item.add")) { draft.items.append(FoodDraftItem()) }
                        .accessibilityIdentifier("logging.food.addItem")
                    if !draft.items.isEmpty {
                        Button(localized("food.preview.action"), action: previewTotals)
                            .accessibilityIdentifier("logging.food.preview")
                    }
                } footer: {
                    if !draft.items.isEmpty {
                        Text(localized("food.amount.help"))
                    }
                }

                if let preview {
                    Section(localized("food.preview.title")) {
                        switch preview {
                        case .success(let totals):
                            totalRow(.energy, value: totals.energy)
                            totalRow(.protein, value: totals.protein)
                            totalRow(.carbohydrates, value: totals.carbohydrates)
                            totalRow(.fat, value: totals.fat)
                        case .failure(let error):
                            Text(message(for: error))
                                .accessibilityIdentifier("logging.food.validation")
                        }
                    }
                }

                if !draft.isEmpty {
                    Button(localized("food.draft.discard"), role: .destructive) { confirmingDiscard = true }
                        .accessibilityIdentifier("logging.food.discard")
                }
            } else {
                Text(localized("food.draft.hidden"))
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .navigationTitle(localized("food.draft.title"))
        .toolbar {
            ToolbarItem(placement: .confirmationAction) {
                Button(localized("food.draft.keep"), action: close)
                    .accessibilityIdentifier("logging.food.keep")
            }
        }
        .alert(localized("food.draft.discard.confirm"), isPresented: $confirmingDiscard) {
            Button(localized("food.draft.discard.action"), role: .destructive) {
                draft = FoodDraft()
                close()
            }
            Button(localized("food.draft.cancel"), role: .cancel) { }
        }
        .onChange(of: draft) { _, _ in preview = nil }
        .onChange(of: locale) { _, _ in preview = nil }
    }

    private func amountField(_ nutrient: FoodDraftField, text: Binding<String>) -> some View {
        let title = nutrient == .servings ? label(nutrient) : format("food.field.with-unit", label(nutrient), unit(nutrient))
        let field = TextField(title, text: text)
            .accessibilityIdentifier("logging.food.\(nutrient.rawValue)")
        #if os(iOS)
        return field.keyboardType(.decimalPad)
        #else
        return field
        #endif
    }

    private func totalRow<Dimension: QuantityDimension>(_ nutrient: FoodDraftField,
                                                         value: ManualNutrientTotal<Dimension>) -> some View {
        let title = label(nutrient)
        let description = switch value {
        case .missing: localized("food.amount.unknown")
        case .partial(let amount): format("food.amount.partial", formatted(amount, nutrient: nutrient))
        case .complete(let amount): formatted(amount, nutrient: nutrient)
        }
        return LabeledContent(title, value: description)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(title)
            .accessibilityValue(description)
            .accessibilityIdentifier("logging.food.total.\(nutrient.rawValue)")
    }

    private func formatted<Dimension: QuantityDimension>(_ amount: Quantity<Dimension>, nutrient: FoodDraftField) -> String {
        let number = amount.value.formatted(.number.precision(.fractionLength(0...6)).locale(locale))
        return format("food.amount.quantity", number, unit(nutrient))
    }

    private func label(_ field: FoodDraftField) -> String {
        switch field {
        case .servings: localized("food.field.servings")
        case .energy: localized("food.field.energy")
        case .protein: localized("food.field.protein")
        case .carbohydrates: localized("food.field.carbohydrates")
        case .fat: localized("food.field.fat")
        }
    }

    private func unit(_ field: FoodDraftField) -> String {
        localized(field == .energy ? "food.unit.kilocalorie" : "food.unit.gram")
    }

    private func message(for error: FoodDraftError) -> String {
        switch error {
        case .missingName(let item): format("food.error.name", item)
        case .invalidAmount(.servings, let item): format("food.error.servings", item)
        case .invalidAmount(let field, let item): format("food.error.amount", label(field), item)
        case .totalOutOfRange: localized("food.error.total")
        }
    }

    private func localized(_ key: String.LocalizationValue) -> String {
        String(localized: key, bundle: .module, locale: locale)
    }

    private func format(_ key: String.LocalizationValue, _ arguments: CVarArg...) -> String {
        String(format: localized(key), locale: locale, arguments: arguments)
    }

    private func previewTotals() {
        do { preview = .success(try draft.totals(locale: locale)) }
        catch let error as FoodDraftError { preview = .failure(error) }
        catch { preview = .failure(.totalOutOfRange) }
    }
}
