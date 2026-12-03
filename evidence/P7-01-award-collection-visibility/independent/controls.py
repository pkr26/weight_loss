import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "independent-package"
source = package / "Sources/MotivationDomain/AwardCollection.swift"
original = source.read_text()
cases = [
    ("restore-stale-details", "self.supportingEventIDs = supportingDetailsRemoved ? [] : supportingEventIDs",
     "self.supportingEventIDs = supportingEventIDs",
     {"testStaleSupportInputsAreDiscardedAndRemainAbsentThroughHideShowCycles"}),
    ("reassign-earned-time", "        Self(fact: fact, supportingEventIDs: supportingEventIDs, retainedAfterCorrection: retainedAfterCorrection,",
     """        let changed = EarnedAwardFact(id: fact.id, workspaceID: fact.workspaceID, rule: fact.rule,
                                      earnedAt: instant ?? fact.earnedAt, ruleTimeZone: TimeZone(identifier: fact.ruleTimeZoneID) ?? .gmt)
        return Self(fact: changed, supportingEventIDs: supportingEventIDs, retainedAfterCorrection: retainedAfterCorrection,""",
     {"testStaleSupportInputsAreDiscardedAndRemainAbsentThroughHideShowCycles", "testTogglingOneAwardPreservesEveryFactAndUntouchedVisibility"}),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "independent-build"), "--jobs", "2", "--filter", "IndependentAwardCollectionTests"]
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
