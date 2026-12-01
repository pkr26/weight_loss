import Foundation

func flag(_ item: URL) throws -> String {
    var fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
    fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
    return String(describing: try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup)
}
func set(_ item: URL, _ excluded: Bool) throws {
    var fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
    var value = URLResourceValues()
    value.isExcludedFromBackup = excluded
    try fresh.setResourceValues(value)
}
func attrs(_ label: String, _ item: URL) throws {
    let process = Process()
    let output = Pipe()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/xattr")
    process.arguments = ["-l", item.path]
    process.standardOutput = output
    try process.run()
    process.waitUntilExit()
    print("XATTR_\(label):", String(data: output.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? "")
}
let parent = FileManager.default.temporaryDirectory.appendingPathComponent("independent-backup-probe-" + UUID().uuidString, isDirectory: true)
try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
let child = parent.appendingPathComponent("fixture.bin")
try Data("synthetic".utf8).write(to: child)
try set(parent, true)
try set(child, true)
print("ROOT", parent.path)
print("EXCLUDED_TRUE parent=\(try flag(parent)) child=\(try flag(child))")
try attrs("TRUE_PARENT", parent)
try attrs("TRUE_CHILD", child)
try set(child, false)
print("CHILD_RESET_FALSE parent=\(try flag(parent)) child=\(try flag(child))")
try attrs("CHILD_FALSE_PARENT", parent)
try attrs("CHILD_FALSE_CHILD", child)
try set(parent, false)
print("PARENT_RESET_FALSE parent=\(try flag(parent)) child=\(try flag(child))")
try attrs("PARENT_FALSE_PARENT", parent)
try attrs("PARENT_FALSE_CHILD", child)
