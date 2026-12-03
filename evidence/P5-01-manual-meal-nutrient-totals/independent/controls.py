import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
package = root / "independent-package"
source = package / "Sources/NutritionDomain/ManualMealComposition.swift"
original = source.read_text()
cases = [
    ("claim-complete", "return knownCount == components.count ? .complete(total) : .partial(total)", "return .complete(total)",
     {"testUnknownAndKnownZeroSeparateInEveryComponentOrder", "testPortionAmountsAreSummedWithoutScalingAndEnergyIsNotDerived"}),
    ("drop-known-zero", "guard let value = component.nutrients[keyPath: nutrient] else { continue }",
     "guard let value = component.nutrients[keyPath: nutrient], value.value != 0 else { continue }",
     {"testUnknownAndKnownZeroSeparateInEveryComponentOrder", "testPortionAmountsAreSummedWithoutScalingAndEnergyIsNotDerived"}),
]
cmd = ["/usr/bin/swift", "test", "--package-path", str(package), "--scratch-path",
       str(root / "independent-build"), "--jobs", "2", "--filter", "IndependentMealTotalsTests"]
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
