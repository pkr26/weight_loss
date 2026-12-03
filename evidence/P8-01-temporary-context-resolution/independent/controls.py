import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "final-independent-package"
source = package / "Sources/GuidanceDomain/TemporaryContext.swift"
original = source.read_text()
cases = [
    ("bypass-purpose", "where constraint.purposeScopes.contains(purpose) && instant < constraint.endsAt",
     "where instant < constraint.endsAt",
     "testPrivateAndOffPurposeConstraintsDoNotChangeContentOrBoundaryTiming"),
    ("inclusive-end", "&& instant < constraint.endsAt",
     "&& instant <= constraint.endsAt",
     "testHalfOpenAdjacentIntervalsNeverReportAChangeAtTheEvaluationInstant"),
    ("retain-all-source-scopes", "active.append(constraint.scoped(to: purpose))",
     "active.append(constraint)",
     "testAdditionalAuthorizationsCannotChangeThePlanningProjection"),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "final-independent-build"), "--jobs", "2", "--filter", "IndependentTemporaryContextTests"]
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
        assert expected in methods, methods
        report.append({"control": name, "compiled": True, "exit": run.returncode, "failed_methods": sorted(methods)})
finally:
    source.write_text(original)
with (root / "restored.log").open("w") as output:
    subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=True)
print(json.dumps(report, indent=2))
