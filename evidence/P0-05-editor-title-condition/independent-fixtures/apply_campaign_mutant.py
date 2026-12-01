"""Apply the exact campaign editor-title condition inversion to a disposable copy."""
import hashlib,json,pathlib,sys
plan=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2])
m=next(m for m in json.loads(plan.read_text())['mutations'] if m['id']=='mut_6d32aec2e61de7ac')
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=='fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b'
start,end=m['utf8Range']['start'],m['utf8Range']['end']
assert data[start:end].decode()==m['originalText']
result=data[:start]+m['replacementText'].encode()+data[end:]
assert hashlib.sha256(result).hexdigest()=='a0b2546b5e4bdcde13f248faa80b7f2bf972e4ddeeb577b9f9be66acf9916a81'
source.write_bytes(result)
print('EXACT_CAMPAIGN_MUTANT_SHA256',hashlib.sha256(result).hexdigest())
