// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "ProductCore",
    platforms: [.iOS(.v18), .watchOS(.v11), .macOS(.v15)],
    products: [
        .library(name: "DomainTypes", targets: ["DomainTypes"]),
        .library(name: "FastingDomain", targets: ["FastingDomain"]),
        .library(name: "HabitsDomain", targets: ["HabitsDomain"])
    ],
    targets: [
        .target(name: "DomainTypes"),
        .target(name: "FastingDomain", dependencies: ["DomainTypes"]),
        .target(name: "HabitsDomain", dependencies: ["DomainTypes"]),
        .testTarget(name: "DomainTypesTests", dependencies: ["DomainTypes"], resources: [.copy("Fixtures")]),
        .testTarget(name: "FastingDomainTests", dependencies: ["FastingDomain", "DomainTypes"]),
        .testTarget(name: "HabitsDomainTests", dependencies: ["HabitsDomain", "DomainTypes"])
    ],
    swiftLanguageModes: [.v6]
)
