import ProtectedLocalStore
func unauthorized(journal: ExperimentalResetIntentJournal) throws { try journal.clear() }
