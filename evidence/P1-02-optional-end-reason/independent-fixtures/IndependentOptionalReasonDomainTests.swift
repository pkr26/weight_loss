import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentOptionalReasonDomainTests: XCTestCase {
    private func uuid(_ text: String) -> UUID { UUID(uuidString: text)! }
    func testManualSessionToWireConstructionPreservesMissingReason() throws {
        let record = RecordID(rawValue: uuid("00000000-0000-4000-8000-000000000001"))!
        let workspace = WorkspaceID(rawValue: uuid("00000000-0000-4000-8000-000000000002"))!
        let start = Instant(millisecondsSince1970: 1_723_456_789_000)!
        let end = Instant(millisecondsSince1970: 1_723_456_789_001)!
        let active = try FastingSession.start(id: record, workspaceID: workspace, at: start, observed: start, targetSeconds: 3_600)
        let completed = try active.ending(at: end, observed: end)
        guard case let .completed(storedEnd, reason) = completed.state else { return XCTFail("explicit local end was not completed") }
        XCTAssertNil(reason); XCTAssertEqual(storedEnd, end); XCTAssertEqual(try completed.completedDurationMilliseconds(), 1)
        let payload = FastEndPayload(endAt: storedEnd, endReason: reason)
        let wire = FastEndCommand(commandID: CommandID(rawValue: uuid("00000000-0000-4000-8000-000000000003"))!,
            deviceID: DeviceID(rawValue: uuid("00000000-0000-4000-8000-000000000004"))!,
            accountGeneration: AccountGeneration(rawValue: uuid("00000000-0000-4000-8000-000000000005"))!,
            aggregateID: record, occurredAt: end, precondition: .revision(ServerRevision(rawValue: 0)!), payload: payload)
        let data = try JSONEncoder().encode(wire)
        let root = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let wirePayload = try XCTUnwrap(root["payload"] as? [String: Any])
        XCTAssertNil(wirePayload["end_reason"])
        XCTAssertEqual(Set(wirePayload.keys), ["end_at"])
        XCTAssertEqual(try FastEndCommand.decodeJSON(data), wire)
        XCTAssertNil(try FastEndCommand.decodeJSON(data).payload.endReason)
        // This manually assembles a synthetic command; no sync adapter is exercised.
    }
}
