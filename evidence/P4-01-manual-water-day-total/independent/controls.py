import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "independent-package"
controls = [
    ("round-decimal", package / "Sources/DomainTypes/Quantity.swift",
     '        return Self(decimalString: NSDecimalString(&sum, Locale(identifier: "en_US_POSIX")))',
     '''        var rounded = Decimal()
        NSDecimalRound(&rounded, &sum, 5, .bankers)
        return Self(decimalString: NSDecimalString(&rounded, Locale(identifier: "en_US_POSIX")))''',
     "testExactSignedDecimalAdditionAtCanonicalBoundsAndCancellation"),
    ("ignore-reporting-zone", package / "Sources/HabitsDomain/ManualWaterHistory.swift",
     "DayKey(containing: addition.occurredAt, reportingTimeZone: reportingTimeZone)",
     "DayKey(containing: addition.occurredAt, reportingTimeZone: TimeZone(secondsFromGMT: 0)!)",
     "testFractionalReportingOffsetAndSkippedDayUseTheSuppliedZone"),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "independent-build"), "--jobs", "2", "--filter", "IndependentManualWaterTests"]
report = []
for name, source, old, new, method in controls:
    original = source.read_text()
    try:
        assert original.count(old) == 1
        source.write_text(original.replace(old, new))
        with (root / (name + ".log")).open("w") as log:
            execution = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=False)
        receipt = (root / (name + ".log")).read_text()
        assert execution.returncode == 1 and "Build complete!" in receipt
        failed = re.findall(r"Test Case .*\b(test\w+)\]' failed", receipt)
        assert method in failed, failed
        report.append({"control": name, "exit": execution.returncode, "failed_methods": failed})
    finally:
        source.write_text(original)
with (root / "restored.log").open("w") as log:
    subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
print(json.dumps(report, indent=2))
