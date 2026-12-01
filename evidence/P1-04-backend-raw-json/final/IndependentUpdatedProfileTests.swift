import Foundation
import XCTest
import DomainTypes

final class IndependentUpdatedProfileTests: XCTestCase {
    func testFastEndRevisionStillHonorsInt64AndUpdatedRawIntegerProfile() throws {
        let fixture = try String(contentsOfFile: "/tmp/p1-backend-independent.P8y5zW/Contracts/v1/fixtures/fast-end.json", encoding: .utf8)
        for (value, expected) in [("0",true),("9223372036854775807",true),("9223372036854775808",false),(String(repeating:"9",count:1024),false),(String(repeating:"9",count:1025),false),("-" + String(repeating:"9",count:1024),false),("-" + String(repeating:"9",count:1025),false)] {
            let raw = fixture.replacingOccurrences(of: "\"revision\": 4", with: "\"revision\": \(value)")
            XCTAssertNotEqual(raw, fixture)
            XCTAssertEqual((try? FastEndCommand.decodeJSON(Data(raw.utf8))) != nil, expected, "revision digits=\(value.count)")
        }
    }
    func testSurrogateAndNumericErrorsStaySafe() throws {
        let fixture = try String(contentsOfFile: "/tmp/p1-backend-independent.P8y5zW/Contracts/v1/fixtures/fast-end.json", encoding: .utf8)
        for value in ["\\ud800", "\\udc00", "SECRET_CANARY", String(repeating:"9",count:1025)] {
            let raw = fixture.replacingOccurrences(of: "choseToEat", with: value)
            do { _ = try FastEndCommand.decodeJSON(Data(raw.utf8)); XCTFail("Invalid reason accepted") }
            catch { XCTAssertFalse(String(reflecting:error).contains("SECRET_CANARY")) }
        }
    }
}
