import Foundation
@main struct BackupToggle {
    static func main() throws {
        let url = URL(fileURLWithPath: CommandLine.arguments[1])
        var target = url
        var values = URLResourceValues(); values.isExcludedFromBackup = false
        try target.setResourceValues(values)
        var fresh = URL(fileURLWithPath: url.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        let actual = try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        print("FRESH_BACKUP_EXCLUSION", actual.map(String.init) ?? "nil")
    }
}
