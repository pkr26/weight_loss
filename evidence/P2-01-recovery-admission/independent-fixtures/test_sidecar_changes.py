import pathlib,subprocess,tempfile
from tree_snapshot import snapshot
base=pathlib.Path(tempfile.mkdtemp(prefix='admission-sidecar-'))
bin=pathlib.Path('/private/tmp/wl-recovery-admission-independent.RdBeGV/ProductData/.build/out/Products/Debug')
def run(worker,*args):
 p=subprocess.run([str(bin/worker),*map(str,args)],text=True,capture_output=True,timeout=30)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
 return p.stdout
for mode in ('remove-wal','replace-shm'):
 case=base/mode;case.mkdir();source=case/'source';root=case/'root'
 assert 'SEED_PROCESS_COMPLETED' in run('AdmissionSourceWorker','seed-and-exit',source)
 assert (source/'GuestRepository.sqlite-wal').exists() and (source/'GuestRepository.sqlite-shm').exists()
 assert 'ROOT_CREATED' in run('AdmissionWorker','create-root',root,source,2,100_000_000)
 result=run('AdmissionWorker',mode,root,source,2,100_000_000)
 assert result.startswith('REFUSED|') and not list(root.glob('stage-*/complete.version'))
 original,stages=snapshot(source),snapshot(root)
 assert run('AdmissionWorker','admit',root,source,2,100_000_000).startswith('REFUSED|')
 assert snapshot(source)==original and snapshot(root)==stages
 print('DURING_COPY_SIDECAR_CHANGE_REJECTED_AND_PARTIAL_PRESERVED',mode,flush=True)
print('TASK_ROOT',base,flush=True)
