import importlib.util,os,socket,subprocess,tempfile
from pathlib import Path
root=Path(os.environ['FOUNDATION_SOURCE_ROOT']); spec=importlib.util.spec_from_file_location('f',root/'scripts/check_foundation.py'); f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
deno='/Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno'
with tempfile.TemporaryDirectory(prefix='weight-loss-foundation-',dir='/private/tmp') as directory:
 scratch=Path(directory); outside=Path('/private/tmp/p1-foundation-deno-forbidden-marker')
 if outside.exists() or outside.is_symlink(): raise SystemExit('outside marker exists')
 server=socket.socket(); server.bind(('127.0.0.1',0)); server.listen(1); server.settimeout(1)
 cmd=[deno,'run','-A','--no-config','--cached-only',str(Path(__file__).with_name('sandbox-deno.ts')),str(server.getsockname()[1]),str(scratch/'allowed'),str(outside)]
 env={'PATH':'/usr/bin:/bin','HOME':str(scratch),'TMPDIR':str(scratch),'DENO_DIR':str(scratch/'deno'),'DENO_NO_UPDATE_CHECK':'1'}
 result=subprocess.run(f.offline_command(cmd,str(scratch)),env=env,capture_output=True,text=True,timeout=30)
 try:
  conn,_=server.accept(); conn.close(); accepted=True
 except socket.timeout: accepted=False
 finally: server.close()
 print('child_exit',result.returncode,'listener_accepted',accepted,'outside_exists',outside.exists()); print(result.stdout.strip())
 if result.returncode or accepted or outside.exists() or not (scratch/'allowed').is_file() or 'network_denied' not in result.stdout or 'outside_write_denied' not in result.stdout:
  print(result.stderr); raise SystemExit('Deno sandbox probe failed')
