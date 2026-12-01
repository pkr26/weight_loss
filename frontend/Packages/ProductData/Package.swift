// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "ProductData",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: [.library(name: "ProtectedLocalStore", targets: ["ProtectedLocalStore"])],
    dependencies: [.package(path: "../ProductCore")],
    targets: [
        .target(name: "ProtectedLocalStore", dependencies: [.product(name: "DomainTypes", package: "ProductCore")]),
        .testTarget(name: "ProtectedLocalStoreTests", dependencies: ["ProtectedLocalStore", .product(name: "DomainTypes", package: "ProductCore")])
    ],
    swiftLanguageModes: [.v6]
)
