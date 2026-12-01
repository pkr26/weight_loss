"""Verify five canonical fixtures in host/iOS standalone and XCTest bundles."""
import hashlib
from pathlib import Path

canonical = Path('/Users/tim/Desktop/zero/weight_loss/Contracts/v1/fixtures')
build = Path('/tmp/wl-optional-reason-independent.5kMnrg')
ios = build / 'ios-build/Build/Products/Debug-iphonesimulator'
host = build / 'ProductCore/.build/out/Products/Debug'
folders = [ios / 'ProductCore_DomainTypesTests.bundle/Fixtures',
           ios / 'DomainTypesTests.xctest/ProductCore_DomainTypesTests.bundle/Fixtures',
           host / 'ProductCore_DomainTypesTests.bundle/Contents/Resources/Fixtures',
           host / 'DomainTypesTests.xctest/Contents/Resources/ProductCore_DomainTypesTests.bundle/Contents/Resources/Fixtures']
names = {'fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json',
         'fast-end-no-reason.json', 'fast-end-no-reason-identical-retry.json'}
for folder in folders:
    assert {item.name for item in folder.iterdir()} == names, folder
    for name in sorted(names):
        data = (folder / name).read_bytes()
        assert data == (canonical / name).read_bytes(), (folder, name)
        print(folder, name, hashlib.sha256(data).hexdigest())
print('FOUR_BUILT_BUNDLES_MATCH_ALL_FIVE_CANONICAL_FIXTURES')
