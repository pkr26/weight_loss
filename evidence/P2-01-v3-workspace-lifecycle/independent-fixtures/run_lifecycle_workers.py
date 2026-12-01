"""Separate-process V3 locator tests over exclusively synthetic fixtures."""
import os,pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source_worker,worker,parent_text,*prefix=sys.argv[1:]
parent=pathlib.Path(parent_text)/('independent-v3-locator-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
def cmd(binary,*args):return prefix+[binary,*map(str,args)]
def run(binary,*args):
 p=subprocess.run(cmd(binary,*args),capture_output=True,text=True,timeout=60)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
 return p.stdout.strip()
def case(label):
 d=parent/label;d.mkdir(mode=0o700);return d,d/'locator',d/'workspace',d/'GuestLocalRepositoryV2'
def getid(out):
 return next(x.split('|',1)[1] for x in out.splitlines() if x.startswith('IDENTITY|'))
def seed(v2):assert 'SEED_PROCESS_COMPLETED' in run(source_worker,'seed-and-exit',v2)
def deny(out):assert 'ERROR|' in out,out

d,root,ws,v2=case('normal');seed(v2);old=snapshot(v2)
out=run(worker,'create',root,ws);assert 'SEEDED' in out;wid=getid(out)
assert wid != '00000000-0000-4000-8000-000000000001'
assert snapshot(v2)==old
out=run(worker,'open',root,ws);assert getid(out)==wid and 'READ|synthetic-lifecycle' in out
assert snapshot(v2)==old
before,tree=snapshot(root),snapshot(ws)
deny(run(worker,'open-foreign-device',root,ws));assert snapshot(root)==before and snapshot(ws)==tree
deny(run(worker,'create',root,ws));assert snapshot(root)==before and snapshot(ws)==tree
assert 'RESET_COMMITTED' in run(worker,'reset',root,ws)
before,tree=snapshot(root),snapshot(ws)
assert 'ERROR|fenced' in run(worker,'open',root,ws)
deny(run(worker,'create',root,ws))
assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
assert 'REPOSITORY_STILL_OPENABLE' in run(source_worker,'open-check',v2)
print('DURABLE_BINDING_RESET_GATE_AND_UNCHANGED_V2',flush=True)

# Every boundary must leave either a safely refused partial/orphan or, after
# completed publication, one exact coherent binding; process kill != power loss.
boundaries=('afterDirectory','afterLock','beforeStartedCreation','afterStartedWrite','afterStartedSync',
 'beforeWorkspaceCreation','afterWorkspaceCreation','afterLocatorCreation','afterLocatorWrite','afterLocatorSync','afterRename','afterDirectorySync')
for stage in boundaries:
 d,root,ws,v2=case('crash-'+stage);seed(v2);old=snapshot(v2)
 p=subprocess.run(cmd(worker,'crash-'+stage,root,ws),capture_output=True,text=True,timeout=60)
 print('SIGKILL',stage,p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode!=0 and 'LIFECYCLE_BOUNDARY|'+stage in p.stdout
 before,tree=snapshot(root),snapshot(ws)
 out=run(worker,'open',root,ws)
 if stage in ('afterRename','afterDirectorySync'):
  assert 'IDENTITY|' in out and 'READ|' in out,out
  # A successful V3 reopen can create its own preflight scratch; locator and V2 remain untouched.
  assert snapshot(root)==before
 else:
  deny(out);assert snapshot(root)==before and snapshot(ws)==tree
 assert snapshot(v2)==old
 prior_root,prior_ws=snapshot(root),snapshot(ws)
 deny(run(worker,'create',root,ws))
 assert snapshot(root)==prior_root and snapshot(ws)==prior_ws and snapshot(v2)==old
 print('SIGKILL_BOUNDARY_RECONCILED',stage,flush=True)

# A complete V3 root without its locator is not recreated or automatically adopted.
d,root,ws,v2=case('missing-locator');seed(v2);assert 'SEEDED' in run(worker,'create',root,ws)
aside=d/'preserved-locator';root.rename(aside)
before,tree,old=snapshot(aside),snapshot(ws),snapshot(v2)
deny(run(worker,'open',root,ws));deny(run(worker,'create',root,ws))
assert not root.exists() and snapshot(aside)==before and snapshot(ws)==tree and snapshot(v2)==old
print('MISSING_LOCATOR_DOES_NOT_ADOPT_EXISTING_V3',flush=True)

# Stop a creator after file fsync while locator root lock is held; competitors
# must not see a published binding or create another workspace.
d,root,ws,v2=case('creator-lock');seed(v2);old=snapshot(v2)
p=subprocess.Popen(cmd(worker,'hold-afterLocatorSync',root,ws),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
line=p.stdout.readline().strip()
# The pending empty verifier can emit before the named pause.
if line=='EMPTY_EXCLUDED_LOCATOR':line=p.stdout.readline().strip()
print('CREATOR_HELD',line,flush=True);assert line=='LIFECYCLE_BOUNDARY_HELD|afterLocatorSync'
before,tree=snapshot(root),snapshot(ws)
deny(run(worker,'open',root,ws));deny(run(worker,'create',root,ws))
assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
out,err=p.communicate(timeout=35);print('CREATOR_EXIT',p.returncode,out.strip(),err.strip(),flush=True)
assert p.returncode==0 and 'SEEDED' in out
assert 'READ|synthetic-lifecycle' in run(worker,'open',root,ws)
assert snapshot(v2)==old
print('LIVE_CREATOR_EXCLUDES_COMPETITORS',flush=True)

# An open V3 owner retains its lease: another lifecycle opener/resetter must
# return busy until the owner exits, then accepted reset gates future opens.
d,root,ws,v2=case('owner-lock');seed(v2);old=snapshot(v2)
p=subprocess.Popen(cmd(worker,'hold-owner',root,ws),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
lines=[]
while len(lines)<4:
 line=p.stdout.readline().strip();lines.append(line)
 if line=='OWNER_HELD':break
print('OWNER',lines,flush=True);assert 'OWNER_HELD' in lines
before,tree=snapshot(root),snapshot(ws)
out=run(worker,'reset',root,ws);assert 'ERROR|busy' in out,out
assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
out,err=p.communicate(timeout=35);print('OWNER_EXIT',p.returncode,out.strip(),err.strip(),flush=True);assert p.returncode==0
assert 'RESET_COMMITTED' in run(worker,'reset',root,ws)
before,tree=snapshot(root),snapshot(ws)
assert 'ERROR|fenced' in run(worker,'open',root,ws)
assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
print('LIFECYCLE_OWNER_LEASE_SERIALIZES_RESET',flush=True)

# Two simultaneous explicit creators can yield only one published workspace.
d,root,ws,v2=case('race');seed(v2);old=snapshot(v2)
ps=[subprocess.Popen(cmd(worker,'create',root,ws),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
results=[]
for p in ps:
 out,err=p.communicate(timeout=50);print('RACE',p.returncode,out.strip(),err.strip(),flush=True);assert p.returncode==0;results.append(out)
assert sum('SEEDED' in x for x in results)==1 and sum('ERROR|' in x for x in results)==1
assert 'READ|synthetic-lifecycle' in run(worker,'open',root,ws) and snapshot(v2)==old
print('COMPETING_CREATORS_ONE_PUBLISHED_BINDING',flush=True)

# Refuse unsafe metadata without touching V3, unrelated data, or links.
for kind in ('pending','missing-active','corrupt-active','future-active','foreign-workspace','changed-started','unknown','active-symlink','active-hardlink'):
 d,root,ws,v2=case('tamper-'+kind);seed(v2);assert 'SEEDED' in run(worker,'create',root,ws)
 active=root/'locator.active';outside=d/'outside'
 if kind=='pending':(root/'locator.pending').write_bytes(b'partial synthetic')
 elif kind=='missing-active':active.rename(d/'preserved-active')
 elif kind=='corrupt-active':active.write_bytes(b'bad synthetic')
 elif kind=='future-active':active.write_bytes(active.read_bytes().replace(b'locator:1',b'locator:9'))
 elif kind=='foreign-workspace':
  text=active.read_text();lines=text.splitlines();lines=[('workspace:00000000-0000-4000-8000-000000000099' if x.startswith('workspace:') else x) for x in lines];active.write_text('\n'.join(lines)+'\n')
 elif kind=='changed-started':(root/'creation.started').write_bytes(b'corrupt started marker')
 elif kind=='unknown':(root/'foreign').write_bytes(b'unknown')
 else:
  active.unlink();outside.write_bytes(b'outside sentinel')
  if kind=='active-symlink':active.symlink_to(outside)
  else:os.link(outside,active)
 before,tree,old=snapshot(root),snapshot(ws),snapshot(v2)
 deny(run(worker,'open',root,ws));deny(run(worker,'create',root,ws))
 assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
 if outside.exists():assert outside.read_bytes()==b'outside sentinel'
 print('LOCATOR_TAMPER_REFUSED_AND_PRESERVED',kind,flush=True)

d,root,ws,v2=case('pending-protection');seed(v2);old=snapshot(v2)
out=run(worker,'reject-pending',root,ws);assert 'EMPTY_EXCLUDED_LOCATOR' in out and 'ERROR|indeterminate' in out
assert (root/'locator.pending').read_bytes()==b''
before,tree=snapshot(root),snapshot(ws);deny(run(worker,'open',root,ws));deny(run(worker,'create',root,ws))
assert snapshot(root)==before and snapshot(ws)==tree and snapshot(v2)==old
print('LOCATOR_PROTECTION_FAILURE_BEFORE_CONTENT',flush=True)
print('TASK_ROOT',parent,flush=True)
