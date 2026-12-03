import json
from pathlib import Path
import re
import subprocess
import sys

scratch = Path(sys.argv[1]).resolve()
package = scratch / "independent-package"
source = package / "Sources/FastingDomain/FastingActionPolicy.swift"
original = source.read_text()
base = ["/usr/bin/swift", "test", "--package-path", str(package),
        "--scratch-path", str(scratch / "independent-build"), "--jobs", "2",
        "--filter", "IndependentFastingActionTests"]
variants = {
    "gate-end": (
        """        case .end:
            guard let history else { return .unavailable(.historyUnavailable) }
            guard let active = history.sessions.first(where: { $0.state == .active }) else {
                return .unavailable(.noActiveSession)
            }
            return .endActiveSession(active.id)""",
        """        case .end:
            return .unavailable(.qualifiedReviewRequired)""",
        "testEndSelectsTheExactActiveIDInAnUnsortedHistory",
    ),
    "collapse-unavailable": (
        "guard let history else { return .unavailable(.historyUnavailable) }",
        "guard let history else { return .unavailable(.noActiveSession) }",
        "testEndDistinguishesMissingReadBothFromKnownEmptyAndFromCompletedOnly",
    ),
}
results = []
try:
    for label, (before, after, method) in variants.items():
        assert original.count(before) == 1
        source.write_text(original.replace(before, after))
        receipt = scratch / f"{label}.log"
        with receipt.open("w") as log:
            process = subprocess.run(base, stdout=log, stderr=subprocess.STDOUT, check=False)
        text = receipt.read_text()
        assert process.returncode == 1 and "Build complete!" in text
        failures = re.findall(r"Test Case .* \b(test\w+)\]' failed", text)
        assert method in failures
        results.append({"mutation": label, "compiled": True, "exit": process.returncode,
                        "failed_test_methods": failures})
finally:
    source.write_text(original)
with (scratch / "restored.log").open("w") as restored:
    subprocess.run(base, stdout=restored, stderr=subprocess.STDOUT, check=True)
print(json.dumps(results, indent=2))
