import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "final-independent-package"
source = package / "Sources/FastingDomain/FastingEndPreparation.swift"
original = source.read_text()
cases = [
    ("final-ignore-session-binding", "guard let clockReview, clockReview.session == session else", "guard let clockReview else",
     "testTimeEvidenceCannotCrossRecordWorkspaceOrCorrectedStart"),
    ("final-ignore-latched-reading", "guard reading?.state == .monitoring,",
     "guard reading != nil,",
     "testBackwardAndBeforeStartClockEvidenceNeverBecomesAnEndPayload"),
    ("final-lost-sticky-review", "self.clockReviewAfterObservation = reading ?? clockReview",
     "self.clockReviewAfterObservation = clockReview",
     "testBackwardAndBeforeStartClockEvidenceNeverBecomesAnEndPayload"),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "final-independent-build"), "--jobs", "2", "--filter", "IndependentEndPreparationTests"]
report = []
try:
    for name, before, after, method in cases:
        assert original.count(before) == 1
        source.write_text(original.replace(before, after))
        path = root / (name + ".log")
        with path.open("w") as output:
            result = subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=False)
        log = path.read_text()
        methods = re.findall(r"Test Case .*\b(test\w+)\]' failed", log)
        assert result.returncode == 1 and "Build complete!" in log
        assert methods == [method], methods
        report.append({"control": name, "compiled": True, "exit": result.returncode, "failed_method": method})
finally:
    source.write_text(original)
with (root / "final-restored.log").open("w") as output:
    subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=True)
print(json.dumps(report, indent=2))
