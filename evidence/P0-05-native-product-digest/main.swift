import Foundation

let arguments = CommandLine.arguments
guard arguments.count == 3 else {
    fputs("Provide the retained products directory and original workspace path.\n", stderr)
    exit(64)
}

let products = URL(fileURLWithPath: arguments[1], isDirectory: true)
let workspace = URL(fileURLWithPath: arguments[2], isDirectory: true)
guard let digest = TestProductHasher.hash(productsDirectory: products, workspaceRoot: workspace) else {
    fputs("No product code digest could be computed.\n", stderr)
    exit(65)
}
print(digest)
