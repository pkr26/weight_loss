import Foundation
import SwiftData

/// This schema is synthetic bootstrap evidence only. It must not store health data.
enum BootstrapFixtureSchemaV1: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [Fixture.self] }

    @Model
    final class Fixture {
        @Attribute(.unique) var id: UUID
        var sequence: Int

        init(id: UUID, sequence: Int) {
            self.id = id
            self.sequence = sequence
        }
    }
}

enum BootstrapFixtureMigrationPlan: SchemaMigrationPlan {
    static var schemas: [any VersionedSchema.Type] { [BootstrapFixtureSchemaV1.self] }
    static var stages: [MigrationStage] { [] }
}
