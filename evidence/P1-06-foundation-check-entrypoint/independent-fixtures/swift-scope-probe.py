import importlib.util,os,socket,subprocess,sys,tempfile
from pathlib import Path
root=Path(os.environ['FOUNDATION_SOURCE_ROOT']); spec=importlib.util.spec_from_file_location('f',root/'scripts/check_foundation.py'); f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
with tempfile.TemporaryDirectory(prefix='weight-loss-foundation-',dir='/private/tmp') as d:
 scratch=Path(d); outside=Path('/private/tmp/p1-foundation-swift-scope-marker')
 if outside.exists() or outside.is_symlink(): raise SystemExit('marker exists')
 server=socket.socket();server.bind(('127.0.0.1',0));server.listen(1);server.settimeout(1)
 code='''from pathlib import Path\nimport socket,sys\nPath(sys.argv[2]).write_text("synthetic")\ns=socket.socket()\ntry: s.connect(("127.0.0.1",int(sys.argv[1]))); print("network_allowed")\nexcept OSError: print("network_denied")'''
 try:
  result=subprocess.run(f.offline_command([sys.executable,'-c',code,str(server.getsockname()[1]),str(outside)],str(scratch),restrict_writes=False),capture_output=True,text=True,timeout=20)
  try: conn,_=server.accept();conn.close();accepted=True
  except socket.timeout: accepted=False
  print('child_exit',result.returncode,'listener_accepted',accepted,'outside_write_allowed',outside.is_file(),result.stdout.strip())
  assert result.returncode==0 and not accepted and outside.read_text()=='synthetic' and 'network_denied' in result.stdout
 finally:
  server.close()
  if outside.is_file(): outside.unlink()
