// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "ProductCore",
    platforms: [.iOS(.v18), .watchOS(.v11), .macOS(.v15)],
    products: [
        .library(name: "DomainTypes", targets: ["DomainTypes"]),
        .library(name: "FastingDomain", targets: ["FastingDomain"])
    ],
    targets: [
        .target(name: "DomainTypes"),
        .target(name: "FastingDomain", dependencies: ["DomainTypes"]),
        .testTarget(name: "DomainTypesTests", dependencies: ["DomainTypes"], resources: [.copy("Fixtures")]),
        .testTarget(name: "FastingDomainTests", dependencies: ["FastingDomain", "DomainTypes"])
    ],
    swiftLanguageModes: [.v6]
)
