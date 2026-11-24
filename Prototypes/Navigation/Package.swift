// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "NavigationPrototype",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [
        .library(name: "NavigationState", targets: ["NavigationState"]),
        .library(name: "StudyPersistence", targets: ["StudyPersistence"]),
        .executable(name: "NavigationChecks", targets: ["NavigationCheckRunner"]),
    ],
    targets: [
        .target(name: "NavigationState"),
        .target(name: "StudyPersistence", dependencies: ["NavigationState"]),
        .target(name: "NavigationCheckSuite", dependencies: ["NavigationState", "StudyPersistence"], path: "Checks/NavigationCheckSuite"),
        .executableTarget(name: "NavigationCheckRunner", dependencies: ["NavigationCheckSuite"], path: "Checks/NavigationCheckRunner"),
        .testTarget(name: "NavigationStateTests", dependencies: ["NavigationCheckSuite"]),
    ],
    swiftLanguageModes: [.v6]
)
