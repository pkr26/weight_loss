# PostgreSQL Public Suffix List source

Replay `python3 -B verify.py --directory PATH --notices OUTPUT` with the
retained `archive.tar.gz` and `acquisition.json` in `PATH`. Acquisition uses
`--acquire` with a fresh directory. Both modes require a fresh notice output
path. Exit `2` reports an unconfirmed upstream transfer. Exit `1` reports
invalid inputs or verification setup. An accepted run retains the exact
computed signed-tree identity and produces the bounded notice archive.

The retained upstream gzip has 300,948 bytes and SHA-256
`7d2e4fb9d9fcf3df60be32ce54f578762390ddc0e334e5d787c82abed7ac7550`.
[Successful acquisition](acquisition.json) · [Earlier unconfirmed replay](initial-acquisition.json) ·
[Verification report](verification.json) · [Notice archive](source-notices.tar.gz) ·
[Exact upstream license](https://raw.githubusercontent.com/publicsuffix/list/1ef6d3bc102c85d12e92be54ec0dad8ee990dd5f/LICENSE)
