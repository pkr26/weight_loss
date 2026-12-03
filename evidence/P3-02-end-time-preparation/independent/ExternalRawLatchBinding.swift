import FastingDomain

func bindExternalRawLatch(session: FastingSession, rawLatch: FastingClockReviewLatch) {
    _ = FastingSessionClockReview(session: session, latch: rawLatch)
}
