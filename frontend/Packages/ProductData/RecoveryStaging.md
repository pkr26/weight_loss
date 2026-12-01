# Protected recovery staging scaffold

The release API can create a new private, versioned staging root or verify an
existing one. It exposes no recovery-copy operation, arbitrary content writer,
or cleanup operation. It is not wired to health storage, CloudKit, an app group,
or the application. Unknown or partially created roots are never adopted.

DEBUG-only tests can write one fixed, embedded synthetic fixture into a uniquely
named stage. The fixed fixture in the executable remains an independent source;
this code cannot delete an actual recovery copy. The directory and each file
are checked for Complete protection and backup exclusion before writing content.
A parent lock serializes cooperating processes, and each stage lock remains held
until its creating process exits. Cleanup takes both locks, checks an exact
ID-bound marker, completion marker, file layout, file types, attributes, and
fixture bytes, and removes only recognized names. Unknown, linked, partial,
active or unverified state is preserved. An interrupted cleanup can itself leave
a partial stage; future cleanup refuses it for explicit investigation.

This is a synthetic lifecycle test scaffold, not a policy for real recovery data.
It does not prove a recovery copy is redundant, implement restore, migration,
erasure or retention, or protect against a malicious process operating as the
same application identity and changing paths concurrently. File protection and
backup exclusion are subject to platform behavior; physical lock/unlock and real
backup/restore tests remain open. File and directory sync calls do not establish
behavior under power loss or hardware failure. DEBUG injection is confined to temporary paths
and replaces only protection-attribute inspection; it is absent from Release.

Foundation's exclusion value can reflect an excluded ancestor: on the tested
macOS host, clearing a child's own flag still reported it as excluded while its
parent remained excluded. These checks verify the value reported at each path;
they do not establish that each child has an independent exclusion attribute or
prove the contents of a backup. Moving a child outside its excluded directory
requires separately setting and verifying its exclusion again.
