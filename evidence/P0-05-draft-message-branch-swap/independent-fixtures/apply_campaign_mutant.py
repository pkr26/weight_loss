"""Apply only the frozen exact message ternary branch-swap in an isolated copy."""
import hashlib,json,pathlib,sys
plan=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2])
mutant=next(m for m in json.loads(plan.read_text())['mutations'] if m['id']=='mut_6aea7c93908bca3b')
data=source.read_bytes();baseline=hashlib.sha256(data).hexdigest()
assert baseline=='fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b'
start,end=mutant['utf8Range']['start'],mutant['utf8Range']['end']
assert data[start:end].decode()==mutant['originalText']
result=data[:start]+mutant['replacementText'].encode()+data[end:]
assert hashlib.sha256(result).hexdigest()=='e1b395e10960b73cb812b4cf9de907d8048c29164364809f420f84a9799e97e2'
source.write_bytes(result)
print('EXACT_CAMPAIGN_MUTANT_SHA256',hashlib.sha256(result).hexdigest())
