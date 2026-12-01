#!/bin/zsh
set -eu
scratch=/tmp/wl-recovery-admission-independent.RdBeGV
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
module=$scratch/release-build/Build/Products/Release-iphonesimulator
for probe in Production Synthetic Failure Internal; do
  if xcrun swiftc -typecheck -target arm64-apple-ios18.0-simulator -sdk "$sdk" -I "$module" "/tmp/p2-recovery-admission-independent/Release${probe}.swift" > "$scratch/release-${probe:l}.log" 2>&1; then
     [[ $probe == Production ]] || exit 1
     print "$probe accepted"
  else
     [[ $probe != Production ]] || exit 1
     print "$probe correctly rejected"
  fi
done
