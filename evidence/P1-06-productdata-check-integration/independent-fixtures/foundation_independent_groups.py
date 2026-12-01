import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(os.environ['FOUNDATION_SOURCE_ROOT'])
spec = importlib.util.spec_from_file_location('foundation_independent', ROOT / 'scripts/check_foundation.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
GROUPS = ['Plan structure', 'Contract fixtures', 'Contract negative tests', 'Entrypoint guard tests', 'ProductCore', 'ProductDesign', 'ProductData', 'Deno backend unit tests']

class IndependentChecks(unittest.TestCase):
    def simulate(self, fail=None, wrong_xcode=False, wrong_swift=False, wrong_deno=False, dependencies=False):
        calls=[]
        def probe(command, *, env, cwd):
            self.assertNotIn('SECRET_TOKEN_CANARY', repr(env))
            self.assertNotIn('SUPABASE_ACCESS_TOKEN', env)
            self.assertNotIn('HTTP_PROXY', env)
            self.assertNotEqual(env.get('HOME'), os.environ.get('HOME'))
            if command[0] == '/usr/bin/getconf': return str(Path(tempfile.gettempdir()).resolve())
            if command[-1] == '-version': return 'Xcode 27.2\nBuild version 27B53' if wrong_xcode else 'Xcode 27.2\nBuild version 27B52'
            if command[0].endswith('/swift'): return 'Apple Swift version 6.4.20' if wrong_swift else 'Apple Swift version 6.4.2'
            return 'deno 2.9.9 (stable)' if wrong_deno else 'deno 2.9.8 (stable)'
        def suite(label, command, *, env, cwd, restrict_writes=True):
            calls.append((label,command,dict(env),cwd,restrict_writes))
            return label != fail
        stdout,stderr=io.StringIO(),io.StringIO()
        with patch.dict(os.environ, {'SUPABASE_ACCESS_TOKEN':'SECRET_TOKEN_CANARY','HTTP_PROXY':'http://SECRET_TOKEN_CANARY'}), \
             patch.object(f,'check_locks'), patch.object(f,'copy_jose_cache'), patch.object(f,'sha256_file',return_value=f.DENO_SHA256), \
             patch.object(Path,'is_file',return_value=True), patch.object(Path,'is_dir',return_value=True), \
             patch.object(f,'probe',side_effect=probe), \
             patch.object(f,'package_has_no_dependencies',return_value=not dependencies), \
             patch.object(f,'run_suite',side_effect=suite), contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            rc=f.main(['--developer-dir','/synthetic/Xcode/Contents/Developer','--deno','/synthetic/deno','--deno-cache','/synthetic/cache'])
        self.assertNotIn('SECRET_TOKEN_CANARY',stdout.getvalue()+stderr.getvalue())
        return rc,calls,stdout.getvalue(),stderr.getvalue()

    def test_all_suite_failures_stop_immediately(self):
        for index,failed in enumerate(GROUPS):
            with self.subTest(failed=failed):
                rc,calls,_,err=self.simulate(fail=failed)
                self.assertEqual(rc,1)
                self.assertEqual([x[0] for x in calls],GROUPS[:index+1])
                self.assertIn('subsequent checks were not run',err)

    def test_success_runs_all_with_offline_isolation(self):
        rc,calls,out,_=self.simulate()
        self.assertEqual(rc,0)
        self.assertEqual([x[0] for x in calls],GROUPS)
        self.assertIn('remain unverified',out)
        for label,cmd,env,cwd,restrict_writes in calls:
            self.assertEqual(restrict_writes, label not in ("ProductCore", "ProductDesign", "ProductData"))
            self.assertNotIn('SUPABASE_ACCESS_TOKEN',env)
            if label in ('ProductCore','ProductDesign','ProductData'):
                self.assertTrue({'--skip-update','--disable-automatic-resolution','--disable-prefetching'}.issubset(cmd))
            if label=='Deno backend unit tests':
                self.assertTrue({'--cached-only','--frozen-lockfile','--deny-net','--deny-env','--deny-run','--deny-write','--no-prompt'}.issubset(cmd))

    def test_wrong_versions_or_unlocked_dependencies_prevent_tests(self):
        for options in ({'wrong_xcode':True},{'wrong_swift':True},{'wrong_deno':True},{'dependencies':True}):
            with self.subTest(options=options):
                rc,calls,_,_=self.simulate(**options)
                self.assertEqual(rc,2)
                self.assertEqual(calls,[])

    def test_each_lock_tamper_rejected(self):
        files=['config/prototype-tools.lock.json','config/toolchain.P0-apple-ci.json','backend/deno.json','backend/deno.lock']
        for filename in files:
            with self.subTest(filename=filename),tempfile.TemporaryDirectory() as t:
                root=Path(t)
                for item in files:
                    target=root/item; target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(ROOT/item,target)
                path=root/filename; data=json.loads(path.read_text())
                if filename.endswith('prototype-tools.lock.json'):
                    next(v for v in data['tools'] if v['id']=='deno')['binary_sha256']='bad'
                elif filename.endswith('toolchain.P0-apple-ci.json'):
                    next(v for v in data['tools'] if v['id']=='xcode')['expected']='bad'
                elif filename.endswith('deno.json'): data['lock']['frozen']=False
                else: data['npm']['jose@6.2.18']['integrity']='bad'
                path.write_text(json.dumps(data))
                with self.assertRaises(f.PrerequisiteError): f.check_locks(root)

if __name__=='__main__': unittest.main(verbosity=2)
