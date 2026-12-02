# P0-05 PostgreSQL NSS certificate candidate source and notice

The lead owns this component. Baseline `af51524`. Acquire the exact
upstream NSS archive from the authenticated candidate recipe. Verify
that its canonical root-stripped NAR matches the separately signed
hash and size. Retain the exact certificate file digest and applicable
bounded notice bytes. Preserve the archive receipt and candidate
provenance.
[Authenticated NSS source recipe](../handoffs/P0-05-postgres-nss-source-recipe.md)

Check the exact certificate relative path, archive framing and regular
file type. The source evidence describes the candidate recipe. Keep
installed build, certificate processing, patches and linked dependency
attribution open. Obtain independent code review and testing on the
same revision.
