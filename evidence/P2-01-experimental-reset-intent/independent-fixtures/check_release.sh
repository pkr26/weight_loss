#!/bin/zsh
set -eu
fence_sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
fence_module=/tmp/wl-reset-intent-independent.9MYe00/release-build/Build/Products/Release-iphonesimulator
for probe in Production Synthetic Injection Failure Clear; do
 if xcrun swiftc -typecheck -target arm64-apple-ios18.0-simulator -sdk "$fence_sdk" -I "$fence_module" "/tmp/p2-erasure-fence-independent/Release${probe}.swift" > "/tmp/wl-reset-intent-independent.9MYe00/release-${probe:l}.log" 2>&1; then
  [[ $probe == Production ]] || exit 1
  print "$probe accepted"
 else
  [[ $probe != Production ]] || exit 1
  print "$probe rejected"
 fi
done
