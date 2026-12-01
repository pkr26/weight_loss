#!/bin/zsh
set -eu
locator_sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
locator_module=/tmp/wl-v3-locator-independent.TMKkyL/release-build/Build/Products/Release-iphonesimulator
for probe in Production DirectV3 Synthetic Injection Boundary; do
 if xcrun swiftc -typecheck -target arm64-apple-ios18.0-simulator -sdk "$locator_sdk" -I "$locator_module" "/tmp/p2-v3-locator-independent/Release${probe}.swift" > "/tmp/wl-v3-locator-independent.TMKkyL/release-${probe:l}.log" 2>&1; then
  [[ $probe == Production ]] || exit 1; print "$probe accepted"
 else
  [[ $probe != Production ]] || exit 1; print "$probe rejected"
 fi
done
