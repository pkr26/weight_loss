import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

root=Path(os.environ['FOUNDATION_SOURCE_ROOT'])
spec=importlib.util.spec_from_file_location('foundation_independent',root/'scripts/check_foundation.py')
f=importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
with tempfile.TemporaryDirectory(prefix='weight-loss-foundation-',dir='/private/tmp') as directory:
    scratch=Path(directory)
    outside=Path('/private/tmp/p1-foundation-independent-forbidden-marker')
    if outside.exists() or outside.is_symlink():
        raise SystemExit('outside marker already exists, refusing test')
    server=socket.socket(); server.bind(('127.0.0.1',0)); server.listen(1); server.settimeout(1)
    child='''import socket,sys\nfrom pathlib import Path\nPath(sys.argv[2]).write_text("allowed")\ntry:\n Path(sys.argv[3]).write_text("forbidden")\n print("outside_write_allowed")\nexcept OSError:\n print("outside_write_denied")\ns=socket.socket(); s.settimeout(1)\ntry:\n s.connect(("127.0.0.1",int(sys.argv[1])))\n print("network_allowed")\nexcept OSError:\n print("network_denied")\n'''
    result=subprocess.run(f.offline_command([sys.executable,'-c',child,str(server.getsockname()[1]),str(scratch/'allowed.txt'),str(outside)],str(scratch)),capture_output=True,text=True,timeout=20)
    try:
        conn,_=server.accept();conn.close();accepted=True
    except socket.timeout:
        accepted=False
    finally:
        server.close()
    print('child_exit',result.returncode,'listener_accepted',accepted,'outside_exists',outside.exists())
    print(result.stdout.strip())
    if result.returncode or accepted or outside.exists() or (scratch/'allowed.txt').read_text()!='allowed' or 'network_denied' not in result.stdout or 'outside_write_denied' not in result.stdout:
        print(result.stderr)
        raise SystemExit('sandbox probe failed')
