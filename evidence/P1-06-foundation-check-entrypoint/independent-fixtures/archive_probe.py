import base64, hashlib, json, os
from pathlib import Path, PurePosixPath
import tarfile
root=Path(os.environ['FOUNDATION_SOURCE_ROOT'])
archive=root/'evidence/P1-06-foundation-check-entrypoint/jose-6.2.18.tgz'
cache=Path('/Users/tim/Library/Caches/weight-loss-dev-tools/foundation-deno-cache/npm/registry.npmjs.org/jose/6.2.18')
expected=json.loads((root/'backend/deno.lock').read_text())['npm']['jose@6.2.18']['integrity']
actual='sha512-'+base64.b64encode(hashlib.sha512(archive.read_bytes()).digest()).decode()
assert actual==expected
with tarfile.open(archive,'r:gz') as t:
    files={}
    for member in t.getmembers():
        p=PurePosixPath(member.name)
        assert p.parts[0]=='package' and '..' not in p.parts and not p.is_absolute()
        if member.isdir(): continue
        assert member.isfile() and len(p.parts)>1
        name=PurePosixPath(*p.parts[1:]).as_posix()
        assert name not in files
        files[name]=hashlib.sha256(t.extractfile(member).read()).digest()
cachefiles={p.relative_to(cache).as_posix():hashlib.sha256(p.read_bytes()).digest() for p in cache.rglob('*') if p.is_file() and not p.is_symlink()}
assert files==cachefiles
h=hashlib.sha256()
for name in sorted(files): h.update(name.encode()+b'\0'+files[name])
print('archive_sri',actual,'matching_files',len(files),'tree_sha256',h.hexdigest())
assert len(files)==80 and h.hexdigest()=='ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013'
