import pathlib,subprocess,sys,uuid
source_worker, worker, parent_text,*prefix=sys.argv[1:]
parent=pathlib.Path(parent_text)/('reset-intent-same-race-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
def cmd(binary,*args):return prefix+[binary,*map(str,args)]
def run(binary,*args):
 p=subprocess.run(cmd(binary,*args),capture_output=True,text=True,timeout=50);assert p.returncode==0;return p.stdout.strip()
for i in range(5):
 case=parent/str(i);case.mkdir();j=case/'journal';r=case/'repository'
 assert run(source_worker,'seed-and-exit',r)=='SEED_PROCESS_COMPLETED'
 assert run(worker,'create',j,r)=='CREATED'
 ps=[subprocess.Popen(cmd(worker,'record',j,r),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
 out=[]
 for p in ps:
  stdout,stderr=p.communicate(timeout=30);assert p.returncode==0;out.append(stdout.strip())
 print('RACE',i,out,flush=True)
 assert out.count('RESULT|recorded')==1 and all(x in ('RESULT|recorded','RESULT|alreadyRecorded','ERROR|busy') for x in out)
 assert run(worker,'record',j,r)=='RESULT|alreadyRecorded'
print('SAME_OPERATION_RETRY_RECONCILES',flush=True)
print('TASK_ROOT',parent,flush=True)
