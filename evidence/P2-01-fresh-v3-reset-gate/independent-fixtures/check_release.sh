#!/bin/zsh
set -eu
v3_sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
v3_module=/tmp/wl-v3-fence-independent.YVKl3X/release-build/Build/Products/Release-iphonesimulator
for probe in Production Synthetic Injection Internal Boundary; do
 if xcrun swiftc -typecheck -target arm64-apple-ios18.0-simulator -sdk "$v3_sdk" -I "$v3_module" "/tmp/p2-reset-enforcement-independent/Release${probe}.swift" > "/tmp/wl-v3-fence-independent.YVKl3X/release-${probe:l}.log" 2>&1; then
  [[ $probe == Production ]] || exit 1; print "$probe accepted"
 else
  [[ $probe != Production ]] || exit 1; print "$probe rejected"
 fi
done
