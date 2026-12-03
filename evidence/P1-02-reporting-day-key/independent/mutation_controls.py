import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
source = root / "independent-package/Sources/DomainTypes/DayKey.swift"
original = source.read_text()
mutations = {
    "current-zone-offset": (
        "        let date = Date(timeIntervalSince1970: Double(instant.millisecondsSince1970) / 1_000)\n"
        "        let offset = Int64(reportingTimeZone.secondsFromGMT(for: date)) * 1_000",
        "        let offset = Int64(reportingTimeZone.secondsFromGMT()) * 1_000",
        "testDateLineShiftSkipsADayInThisZone",
    ),
    "one-second-offset-error": (
         "        let offset = Int64(reportingTimeZone.secondsFromGMT(for: date)) * 1_000",
         "        let offset = Int64(reportingTimeZone.secondsFromGMT(for: date)) * 1_000 + 1_000",
         "testQuarterHourReportingZoneFlipsExactlyAtLocalMidnight",
    ),
}

report = []
try:
    for name, (before, after, method) in mutations.items():
        assert original.count(before) == 1
        source.write_text(original.replace(before, after))
        cmd = ["/usr/bin/swift", "test", "--package-path", str(root / "independent-package"),
               "--scratch-path", str(root / "independent-build"), "--jobs", "2",
               "--filter", "IndependentReportingDayTests"]
        with (root / (name + ".log")).open("w") as log:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=False)
        log = (root / (name + ".log")).read_text()
        expected_path = "IndependentReportingDayTests " + method
        assert "Build complete!" in log and result.returncode != 0
        assert re.search(re.escape(expected_path) + r"\]' failed", log), log
        failed = [m for m in re.findall(r"Test Case.+\b(test\w+)\]' failed", log)]
        report.append({"variant": name, "exit": result.returncode, "failed_test_methods": failed})
finally:
    source.write_text(original)
print(json.dumps(report, indent=2))
