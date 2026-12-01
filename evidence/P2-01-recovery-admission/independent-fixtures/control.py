import os,pathlib,subprocess,tempfile,uuid,json,time
base=pathlib.Path(tempfile.mkdtemp(prefix='detached-admission-control-'))
bin=pathlib.Path('/private/tmp/p2-recovery-admission-diagnostic/ProductData/.build/out/Products/Debug')
source=base/'source'
def run(name,*args):
 p=subprocess.run([str(bin/name),*map(str,args)],text=True,capture_output=True,timeout=60)
 print(name,args[0],p.returncode,repr(p.stdout),repr(p.stderr),flush=True)
 assert p.returncode==0
 return p.stdout
run('AdmissionSourceWorker','seed-and-exit',source)
file=source/'GuestRepository.sqlite'
def st():
 s=file.stat(); return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
initial=st(); print('INITIAL_FILE_STAT',initial,flush=True)
for i in range(25):
 root=base/('root'+str(i)); before=st()
 run('AdmissionDiagnosticWorker','create-root',root,source,1,100_000_000)
 result=run('AdmissionDiagnosticWorker','admit',root,source,1,100_000_000)
 after=st(); print('ITERATION',i,'before',before,'after',after,'admitted',result.startswith('ADMITTED|'),flush=True)
 if not result.startswith('ADMITTED|'):
  print('CONTROL_FAILURE_PRESERVED',base,flush=True); break
else: print('25_SEPARATE_PROCESS_ADMISSIONS_PASSED',base,flush=True)
