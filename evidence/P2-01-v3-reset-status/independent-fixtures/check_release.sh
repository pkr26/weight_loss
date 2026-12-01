#!/bin/zsh
set -eu
status_sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
status_module=/tmp/wl-v3-status-independent.wcmVyA/release-build/Build/Products/Release-iphonesimulator
for probe in Production Synthetic Boundary Internal Clear; do
 if xcrun swiftc -typecheck -target arm64-apple-ios18.0-simulator -sdk "$status_sdk" -I "$status_module" "/tmp/p2-v3-reset-status-independent/Release${probe}.swift" > "/tmp/wl-v3-status-independent.wcmVyA/release-${probe:l}.log" 2>&1; then
  [[ $probe == Production ]] || exit 1; print "$probe accepted"
 else
  [[ $probe != Production ]] || exit 1; print "$probe rejected"
 fi
done
