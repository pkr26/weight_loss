import NavigationCheckSuite
import XCTest

@MainActor
final class NavigationStateTests: XCTestCase {
    func testNavigationInvariantSuite() async {
        let result = await NavigationCheckSuite().run()
        XCTAssertTrue(result.failures.isEmpty, result.failures.joined(separator: "\n"))
        XCTAssertGreaterThan(result.assertions, 200)
    }
}
