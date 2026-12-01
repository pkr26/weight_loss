import Darwin
import Foundation
import XCTest

final class IndependentInjectedFoundationFailure: XCTestCase {
    func testFixtureIsolationThenDeliberatelyFail() throws {
        let env = ProcessInfo.processInfo.environment
        let scratch = try XCTUnwrap(env["TMPDIR"])
        let names = ["WL_P2_TEST_ROOT", "WL_P2_ATOMIC_TEST_ROOT", "WL_GUEST_IDENTITY_TEST_ROOT"]
        let roots = try names.map { try XCTUnwrap(env[$0]) }
        let fixtureParent = URL(fileURLWithPath: roots[0]).deletingLastPathComponent().resolvingSymlinksInPath()
        let userTemp = URL(fileURLWithPath: NSTemporaryDirectory()).resolvingSymlinksInPath()
        print("INDEPENDENT_FOUNDATION_SCRATCH=\(scratch)")
        print("INDEPENDENT_FOUNDATION_FIXTURES=\(fixtureParent.path)")
        XCTAssertEqual(Set(roots).count, 3)
        XCTAssertTrue(fixtureParent.path.hasPrefix(userTemp.path + "/weight-loss-foundation-fixtures-"))
        XCTAssertNotEqual(fixtureParent.path, URL(fileURLWithPath: scratch).resolvingSymlinksInPath().path)
        for root in roots {
            XCTAssertEqual(URL(fileURLWithPath: root).deletingLastPathComponent().resolvingSymlinksInPath(), fixtureParent)
            let attrs = try FileManager.default.attributesOfItem(atPath: root)
            XCTAssertEqual((attrs[.posixPermissions] as? NSNumber)?.intValue, 0o700)
            XCTAssertEqual((attrs[.ownerAccountID] as? NSNumber)?.uint32Value, getuid())
            let marker = URL(fileURLWithPath: root).appendingPathComponent("independent-fixture-marker")
            try Data("synthetic".utf8).write(to: marker)
            XCTAssertTrue(FileManager.default.fileExists(atPath: marker.path))
        }
        XCTFail("INDEPENDENT_PRODUCTDATA_FAILURE_CANARY")
    }
}
