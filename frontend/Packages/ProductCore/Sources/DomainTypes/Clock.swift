/// A source of current time supplied to domain operations by the caller.
public protocol Clock: Sendable {
    func now() -> Instant
}
