# NSS candidate source and certificate notice

The declared NSS archive URL returned HTTP 301 to the exact matching
archive path under Mozilla's GitHub repository. That URL redirected to
codeload, which returned the 76,920,341-byte gzip archive with HTTP 200.
Both acquisition rounds remain in the evidence.
[Original request](initial-download-attempts.json) · [Completed route](download-attempts.json)

The verifier checked the compressed snapshot, TAR framing and exact
release root. The root-stripped Nix archive matched the signed source
SHA-256 and size of 190,466,784 bytes. In the verified tree,
`lib/ckfw/builtins/certdata.txt` is a regular file of 1,466,226 bytes.
The notice archive retains the root `COPYING` file and exact Mozilla
Public License notice from lines 2–4 of `certdata.txt`.
[Verification report](verification.json) · [Notice archive](source-notices.tar.gz)
· [Signed source metadata](../P0-05-postgres-nss-source-recipe/README.md)

The report SHA-256 is
`9da1973104b1d72cfbb816ac2b75ded8fe8cfd8abc09a8e6d392a09dff528ab2`.
The notice archive SHA-256 is
`20930a2ddc7967ca3ae6facdf8852f289d201187972c21f92c826c4c160708bc`.
The source objects and notices describe the candidate recipe. Installed
certificate processing and build attribution remain open.

```sh
python3 -I -B -S evidence/P0-05-postgres-nss-source-notice/verify.py \
  --archives /path/to/archives --notices /path/to/new-notices.tar.gz
```
