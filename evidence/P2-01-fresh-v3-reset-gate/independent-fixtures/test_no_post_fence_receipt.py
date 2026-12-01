"""After worker exit inspect only detached synthetic SQLite copies."""
import pathlib,shutil,sqlite3,sys,tempfile
from tree_snapshot import snapshot
parent=pathlib.Path(sys.argv[1])
for stage in ('beforeRead','afterRead','beforeApply','afterApply'):
 root=parent/('barrier-'+stage)/'workspace';store=root/'storage'/'store';before=snapshot(root)
 with tempfile.TemporaryDirectory(prefix='detached-v3-receipt-') as dest:
  d=pathlib.Path(dest)
  for suffix in ('','-wal','-shm'):
   file=store/('GuestRepository.sqlite'+suffix)
   if file.exists(): shutil.copy2(file,d/file.name)
  db=sqlite3.connect('file:'+str(d/'GuestRepository.sqlite')+'?mode=ro',uri=True)
  tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
  table=next(x for x in tables if x.upper().endswith('RECEIPT'))
  commands=[r[0].lower() for r in db.execute('SELECT ZCOMMANDID FROM "'+table+'"')]
  db.close()
  assert commands==['00000000-0000-4000-8000-00000000000b'],commands
  print('ONLY_PRE_FENCE_RECEIPT',stage,commands,flush=True)
 assert snapshot(root)==before
print('NO_POST_FENCE_COMMIT_IN_DETACHED_COPIES',flush=True)
