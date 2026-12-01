"""Apply only the exact campaign editor-heading branch swap in a throwaway copy."""
import hashlib,json,pathlib,sys
plan=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2])
m=next(m for m in json.loads(plan.read_text())['mutations'] if m['id']=='mut_46a997fbcc15ae21')
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=='fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b'
start,end=m['utf8Range']['start'],m['utf8Range']['end']
assert data[start:end].decode()==m['originalText']
result=data[:start]+m['replacementText'].encode()+data[end:]
assert hashlib.sha256(result).hexdigest()=='d7c0de6a0f9b71b9c200050723f6ab13687e30cd4932d7ec2f5c336b8791afac'
source.write_bytes(result)
print('EXACT_CAMPAIGN_MUTANT_SHA256',hashlib.sha256(result).hexdigest())
