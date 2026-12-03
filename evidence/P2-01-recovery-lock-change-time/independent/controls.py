import json
from pathlib import Path
import re
import subprocess
import sys

scratch = Path(sys.argv[1])
package = scratch / "independent-package/frontend/Packages/ProductData"
source = package / "Sources/ProtectedLocalStore/RecoveryAdmission.swift"
original = source.read_text()
tail = "lhs.st_ctimespec.tv_sec == rhs.st_ctimespec.tv_sec && lhs.st_ctimespec.tv_nsec == rhs.st_ctimespec.tv_nsec"
cases = [
    ("require-lock-ctime", "        sameFileAndModification(descriptor, path) &&",
     """        sameFileAndModification(descriptor, path) &&
            descriptor.st_ctimespec.tv_sec == path.st_ctimespec.tv_sec &&
            descriptor.st_ctimespec.tv_nsec == path.st_ctimespec.tv_nsec &&""",
     "testActualRecoveryLockStatAcceptsCtimeDriftAndRejectsMetadataAndIdentityChanges"),
    ("ignore-source-ctime", "        Self.sameFileAndModification(lhs, rhs) &&\n            " + tail,
     "        Self.sameFileAndModification(lhs, rhs)",
     "testChangedDatabaseCtimeAloneStillPreventsCompletingRecoveryCopy"),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(scratch / "independent-build"), "--jobs", "2", "--filter", "IndependentRecoveryLockTests"]
reports = []
try:
    for name, old, new, expected in cases:
        assert original.count(old) == 1
        source.write_text(original.replace(old, new))
        with (scratch / (name + ".log")).open("w") as output:
            execution = subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=False)
        transcript = (scratch / (name + ".log")).read_text()
        assert execution.returncode == 1 and "Build complete!" in transcript
        failed = re.findall(r"Test Case .*\b(test\w+)\]' failed", transcript)
        assert failed == [expected], failed
        reports.append({"control": name, "exit": execution.returncode, "failed_test": expected})
finally:
    source.write_text(original)
with (scratch / "restored.log").open("w") as output:
    subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT, check=True)
print(json.dumps(reports, indent=2))
