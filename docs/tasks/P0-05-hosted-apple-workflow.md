# P0-05 hosted Apple qualification workflow

Baseline `2b00f9a`. The lead owns the local manual qualification workflow.
Separate review and testing evaluate the same final revision.

Use the reviewed Apple hosted candidate and immutable checkout action.
Run the image, developer directory, Xcode and SDK guard before building.
Keep the scope at synthetic Swift host checks and the unsigned iOS Simulator
build for the navigation study and its XCTest target.
Require a manually dispatched job with read-only repository permission.
Use no product accounts, signing credentials or production data.

Validate the exact workflow structure, shell commands, real guard drift and
the Swift/build steps locally. The actual hosted runner must produce its own result for the synthetic build. Publication and dispatch
are separate from the local change. The P1 production CI remains scheduled
for P1.
