from decimal import Decimal
import random,pathlib
rng=random.Random(75119)
out=pathlib.Path('/tmp/p1-quantity-independent.GI3Kfp/cases.tsv')
with out.open('w') as f:
 for _ in range(10000):
  integer=str(rng.randrange(0,10**14))
  integer=('0'*rng.randrange(4))+integer
  count=rng.randrange(7)
  frac=''.join(str(rng.randrange(10)) for _ in range(count))
  value=('-' if rng.randrange(2) else '')+integer+('.'+frac if count else '')
  decimal=Decimal(value)
  normalized=format(decimal,'.6f')
  if decimal==0: normalized='0.000000'
  f.write(value+'\t'+normalized+'\n')
