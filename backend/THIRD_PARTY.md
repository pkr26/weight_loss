# Backend dependency metadata

- `jose` **6.2.18**, source [panva/jose](https://github.com/panva/jose/tree/v6.2.18), npm artifact `jose-6.2.18.tgz`, MIT license ([copy](licenses/jose-6.2.18-MIT.txt)). The exact npm integrity hash is recorded in [deno.lock](deno.lock). This version has no runtime npm dependencies.
- The verifier uses `jwtVerify` and Web Crypto. It does not implement cryptographic verification itself, and it performs no remote JWKS fetch.

Deno 2.9.8 is the pinned local test tool. The checked-in Deno config freezes the lockfile; offline verification uses the cached npm artifact and `--cached-only --frozen`.
