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
                    TextField("Describe your meal", text: $draft.note, axis: .vertical)
                        .lineLimit(3...6)
                        .accessibilityLabel("Meal note")
                        .accessibilityIdentifier("logging.food.note")
                } header: {
                    Text("Meal note")
                } footer: {
                    Text("This draft is available for this app session. Meal records aren't saved yet.")
                }

                ForEach($draft.items) { $item in
                    Section("Food item") {
                        TextField("Food name", text: $item.name)
                            .accessibilityIdentifier("logging.food.name")
                        amountField("Servings", text: $item.servings, id: "servings")
                        amountField("Energy (kcal)", text: $item.energy, id: "energy")
                        amountField("Protein (g)", text: $item.protein, id: "protein")
                        amountField("Carbohydrates (g)", text: $item.carbohydrates, id: "carbohydrates")
                        amountField("Fat (g)", text: $item.fat, id: "fat")
                        Button("Remove food item", role: .destructive) {
                            let id = item.id
                            draft.items.removeAll { $0.id == id }
                        }
                    }
                }

                Section {
                    Button("Add food item") { draft.items.append(FoodDraftItem()) }
                        .accessibilityIdentifier("logging.food.addItem")
                    if !draft.items.isEmpty {
                        Button("Preview totals", action: previewTotals)
                            .accessibilityIdentifier("logging.food.preview")
                    }
                } footer: {
                    if !draft.items.isEmpty {
                        Text("Enter nutrient amounts for the portion you ate. Leave unknown amounts blank.")
                    }
                }

                if let preview {
                    Section("Nutrient preview") {
                        switch preview {
                        case .success(let totals):
                            totalRow("Energy", value: totals.energy, id: "energy")
                            totalRow("Protein", value: totals.protein, id: "protein")
                            totalRow("Carbohydrates", value: totals.carbohydrates, id: "carbohydrates")
                            totalRow("Fat", value: totals.fat, id: "fat")
                        case .failure(let error):
                            Text(error.message)
                                .accessibilityIdentifier("logging.food.validation")
                        }
                    }
                }

                if !draft.isEmpty {
                    Button("Discard draft", role: .destructive) { confirmingDiscard = true }
                        .accessibilityIdentifier("logging.food.discard")
                }
            } else {
                Text("Draft hidden")
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .navigationTitle("Food draft")
        .toolbar {
            ToolbarItem(placement: .confirmationAction) {
                Button("Keep draft", action: close)
                    .accessibilityIdentifier("logging.food.keep")
            }
        }
        .alert("Discard draft?", isPresented: $confirmingDiscard) {
            Button("Discard", role: .destructive) {
                draft = FoodDraft()
                close()
            }
            Button("Cancel", role: .cancel) { }
        }
        .onChange(of: draft) { _, _ in preview = nil }
    }

    private func amountField(_ title: LocalizedStringKey, text: Binding<String>, id: String) -> some View {
        let field = TextField(title, text: text)
            .accessibilityIdentifier("logging.food.\(id)")
        #if os(iOS)
        return field.keyboardType(.decimalPad)
        #else
        return field
        #endif
    }

    private func totalRow<Dimension: QuantityDimension>(_ title: String, value: ManualNutrientTotal<Dimension>,
                                                         id: String) -> some View {
        let description = switch value {
        case .missing: "Unknown"
        case .partial(let amount): "\(formatted(amount)) known subtotal"
        case .complete(let amount): formatted(amount)
        }
        return LabeledContent(title, value: description)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(title)
            .accessibilityValue(description)
            .accessibilityIdentifier("logging.food.total.\(id)")
    }

    private func formatted<Dimension: QuantityDimension>(_ amount: Quantity<Dimension>) -> String {
        let number = amount.value.formatted(.number.precision(.fractionLength(0...6)).locale(locale))
        return "\(number) \(amount.unit.rawValue)"
    }

    private func previewTotals() {
        do { preview = .success(try draft.totals(locale: locale)) }
        catch let error as FoodDraftError { preview = .failure(error) }
        catch { preview = .failure(.totalOutOfRange) }
    }
}
