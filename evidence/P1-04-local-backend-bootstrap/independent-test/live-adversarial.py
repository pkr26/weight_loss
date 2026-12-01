from pathlib import Path
import importlib.util,subprocess,uuid
p=Path('/tmp/p1-local-backend-independent.43jIUW/backend/scripts/local_backend.py');s=importlib.util.spec_from_file_location('g',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);g=m.Guard();g.pins();marker=g.load();g.verify(marker)
name='independent-test-'+uuid.uuid4().hex
nonce=uuid.uuid4().hex
created=False
try:
    got=g.docker('volume','create','--label','independent.test.owner='+nonce,name)
    assert got==name;created=True
    volume=g.inspect('volume',name)
    assert volume['Name']==name and volume.get('Labels',{}).get('independent.test.owner')==nonce
    result=subprocess.run([str(p.parent/'local-db.sh'),'status'],capture_output=True,text=True)
    print('Foreign extra volume refused:',result.returncode != 0 and 'Unexpected task volume' in result.stderr)
    assert result.returncode != 0 and 'Unexpected task volume' in result.stderr
    print('No synthetic marker leaked:',nonce not in result.stdout+result.stderr)
finally:
    if created:
        volume=g.inspect('volume',name)
        assert volume['Name']==name and volume.get('Labels',{}).get('independent.test.owner')==nonce
        g.docker('volume','rm',name)
        print('Only own labeled test volume removed:',True)
assert g.verify(marker) is not None
print('Recorded database and volume still verified:',True)
