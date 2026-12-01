# P0-05 planning-validator input closure

The active validator mutation plan now fingerprints every Markdown file
under docs along with its nine explicit inputs. The runner and gate expand
the same contained patterns. A new, modified or removed file invalidates a
report. The resolver rejects symlinked directories before copying the tree
so a test clone cannot read untracked Markdown through an alias.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`1a58c8bfe774b4363ed0f2bb255187fb8c046d9d`. The independent tester matched
228 Markdown files and nine explicit inputs at that revision, confirmed
inside/outside symlink rejection and ran all 223 Python tests and the
structural validator. [Input audit](../../evidence/P0-05-mutation-input-closure/independent-closure.json)

The previous Python prerequisite result remains archived with its own
revision. The shared runner and gate changed, so their component reports
need fresh evidence before P0 advances. No product or migration changed.
