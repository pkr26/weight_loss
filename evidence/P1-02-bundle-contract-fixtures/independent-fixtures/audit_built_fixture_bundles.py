"""Verify bytes in both standalone and embedded host/iOS test resources."""
import hashlib
from pathlib import Path

source = Path('/Users/tim/Desktop/zero/weight_loss/Contracts/v1/fixtures')
build = Path('/tmp/wl-fixture-independent.CzogAH')
ios = build / 'ios-build/Build/Products/Debug-iphonesimulator'
host = build / 'ProductCore/.build/out/Products/Debug'
folders = [ios / 'ProductCore_DomainTypesTests.bundle/Fixtures',
           ios / 'DomainTypesTests.xctest/ProductCore_DomainTypesTests.bundle/Fixtures',
           host / 'ProductCore_DomainTypesTests.bundle/Contents/Resources/Fixtures',
           host / 'DomainTypesTests.xctest/Contents/Resources/ProductCore_DomainTypesTests.bundle/Contents/Resources/Fixtures']
names = {'fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json'}
for folder in folders:
    assert {p.name for p in folder.iterdir()} == names, folder
    for name in sorted(names):
        actual = (folder / name).read_bytes()
        assert actual == (source / name).read_bytes(), (folder, name)
        print(folder, name, hashlib.sha256(actual).hexdigest(), flush=True)
print('FOUR_ACTUAL_TEST_RESOURCE_BUNDLES_MATCH_ALL_THREE_CANONICAL_FILES', flush=True)
