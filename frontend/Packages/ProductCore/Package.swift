// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "ProductCore",
    platforms: [.iOS(.v18), .watchOS(.v11), .macOS(.v15)],
    products: [
        .library(name: "DomainTypes", targets: ["DomainTypes"]),
        .library(name: "FastingDomain", targets: ["FastingDomain"]),
        .library(name: "HabitsDomain", targets: ["HabitsDomain"]),
        .library(name: "NutritionDomain", targets: ["NutritionDomain"]),
        .library(name: "ProgressDomain", targets: ["ProgressDomain"]),
        .library(name: "MotivationDomain", targets: ["MotivationDomain"])
    ],
    targets: [
        .target(name: "DomainTypes"),
        .target(name: "FastingDomain", dependencies: ["DomainTypes"]),
        .target(name: "HabitsDomain", dependencies: ["DomainTypes"]),
        .target(name: "NutritionDomain", dependencies: ["DomainTypes"]),
        .target(name: "ProgressDomain", dependencies: ["DomainTypes", "FastingDomain"]),
        .target(name: "MotivationDomain", dependencies: ["DomainTypes"]),
        .testTarget(name: "DomainTypesTests", dependencies: ["DomainTypes"], resources: [.copy("Fixtures")]),
        .testTarget(name: "FastingDomainTests", dependencies: ["FastingDomain", "DomainTypes"]),
        .testTarget(name: "HabitsDomainTests", dependencies: ["HabitsDomain", "DomainTypes"]),
        .testTarget(name: "NutritionDomainTests", dependencies: ["NutritionDomain", "DomainTypes"]),
        .testTarget(name: "ProgressDomainTests", dependencies: ["ProgressDomain", "FastingDomain", "DomainTypes"]),
        .testTarget(name: "MotivationDomainTests", dependencies: ["MotivationDomain", "DomainTypes"])
    ],
    swiftLanguageModes: [.v6]
)
