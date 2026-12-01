"""Apply exact frozen draft-status mutant in a throwaway source copy."""
import hashlib,json,pathlib,sys
plan=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2])
m=next(m for m in json.loads(plan.read_text())['mutations'] if m['id']=='mut_ad36308b37a52b26')
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=='fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b'
start,end=m['utf8Range']['start'],m['utf8Range']['end']
assert data[start:end].decode()==m['originalText']
result=data[:start]+m['replacementText'].encode()+data[end:]
assert hashlib.sha256(result).hexdigest()=='9d65ed5adc69bcd56d1814e00b956c82011c0984f8400b6b0beedfc711f3cc4b'
source.write_bytes(result)
print('EXACT_CAMPAIGN_MUTANT_SHA256',hashlib.sha256(result).hexdigest())
