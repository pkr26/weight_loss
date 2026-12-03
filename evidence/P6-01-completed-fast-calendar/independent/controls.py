import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "independent-package"
source = package / "Sources/ProgressDomain/CompletedFastCalendar.swift"
original = source.read_text()
cases = [
    ("start-day", "DayKey(containing: end, reportingTimeZone: reportingTimeZone)",
     "DayKey(containing: session.startedAt, reportingTimeZone: reportingTimeZone)",
     {"testFallBackMidnightAndRepeatedWallHourUseRecordedEndInstants", "testAdjacentCompletedFastDurationsRemainExactAcrossTheEntireRepresentedRange"}),
    ("include-active", """            guard case .completed(let end, _) = session.state,
                  let duration = try session.completedDurationMilliseconds() else { continue }""",
     """            let end: Instant
            switch session.state {
            case .completed(let actual, _): end = actual
            case .active: end = session.startedAt
            }
            let duration = try session.completedDurationMilliseconds() ?? 0""",
     {"testActiveOnlyHistoryIsAbsentEvenWhenItsStartWouldBeOutOfRangeInTheReportingZone"}),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "independent-build"), "--jobs", "2", "--filter", "IndependentFastCalendarTests"]
report = []
try:
    for name, before, after, expected in cases:
        assert original.count(before) == 1
        source.write_text(original.replace(before, after))
        path = root / (name + ".log")
        with path.open("w") as output:
            run = subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=False)
        log = path.read_text()
        methods = set(re.findall(r"Test Case .*\b(test\w+)\]' failed", log))
        assert "Build complete!" in log and run.returncode == 1
        assert methods == expected, methods
        report.append({"control": name, "compiled": True, "exit": run.returncode, "failed_methods": sorted(methods)})
finally:
    source.write_text(original)
with (root / "restored.log").open("w") as output:
    subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=True)
print(json.dumps(report, indent=2))
