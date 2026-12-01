// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "ProductFeatures",
    defaultLocalization: "en",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: [.library(name: "RunningTimerFeature", targets: ["RunningTimerFeature"]),
               .library(name: "FastingCorrectionFeature", targets: ["FastingCorrectionFeature"]),
               .library(name: "FastingHistoryFeature", targets: ["FastingHistoryFeature"])],
    dependencies: [.package(path: "../ProductCore"), .package(path: "../ProductDesign")],
    targets: [
        .target(name: "RunningTimerFeature", dependencies: [
            .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore"),
            .product(name: "DesignSystem", package: "ProductDesign")
        ], resources: [.process("Resources")]),
        .target(name: "FastingCorrectionFeature", dependencies: [
            .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore"),
            .product(name: "DesignSystem", package: "ProductDesign")
        ], resources: [.process("Resources")]),
        .target(name: "FastingHistoryFeature", dependencies: ["FastingCorrectionFeature",
            .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore"),
            .product(name: "DesignSystem", package: "ProductDesign")], resources: [.process("Resources")]),
        .testTarget(name: "FastingHistoryFeatureTests", dependencies: ["FastingHistoryFeature",
            .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore")]),
        .testTarget(name: "FastingCorrectionFeatureTests", dependencies: ["FastingCorrectionFeature",
            .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore")]),
        .testTarget(name: "RunningTimerFeatureTests", dependencies: [
            "RunningTimerFeature", .product(name: "FastingDomain", package: "ProductCore"),
            .product(name: "DomainTypes", package: "ProductCore")
        ])
    ],
    swiftLanguageModes: [.v6]
)
