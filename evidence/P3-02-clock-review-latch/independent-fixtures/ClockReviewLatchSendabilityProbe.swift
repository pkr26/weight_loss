import FastingDomain

func transfer(_ latch: FastingClockReviewLatch) async -> FastingClockReviewLatch {
    await Task.detached { latch }.value
}
