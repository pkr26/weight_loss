import copy, importlib.util, pathlib, sys, tempfile, unittest
from unittest.mock import patch

path=pathlib.Path(sys.argv.pop(1));spec=importlib.util.spec_from_file_location('independent_guard_target',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class IndependentBootstrapGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="independent-bootstrap-guard-")
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name) / "task"
        self.root.mkdir(mode=0o700)
        (self.root / "home").mkdir(mode=0o700)
    def make_guard(self, **kwargs):
        return module.Guard(root=self.root, home=pathlib.Path(self.temp.name) / "non-task-home", **kwargs)
    def marker(self):
        return {'engine':'owned-engine','volume':None,'container':None,'network':None,
                'networks':{'bridge':'old-bridge','host':'host-id','none':'none-id'},
                'bridge_shape':{'Name':'bridge','Driver':'bridge','Options':{'com.docker.network.bridge.default_bridge':'true'}}}
    def test_same_name_engine_with_foreign_id_is_rejected_before_resource_access(self):
        calls=[]
        def runner(argv,env):
            calls.append(argv[1:]);return '{"Name":"colima-'+module.PROFILE+'","ServerVersion":"29.5.2","ID":"foreign-engine"}'
        guard=self.make_guard(runner=runner);marker=self.marker()
        with patch.object(guard,'lima',return_value={'status':'Running'}), patch.object(guard,'select_socket',side_effect=lambda:setattr(guard,'socket',pathlib.Path('/synthetic/task.sock'))), patch.object(guard,'volume') as volume:
            with self.assertRaisesRegex(module.Refused,'engine identity changed'):guard.verify(marker)
            volume.assert_not_called()
        self.assertEqual(calls,[['info','--format','{{json .}}']])
    def test_same_name_foreign_volume_and_foreign_network_are_rejected(self):
        for what in ['volume','network']:
            with self.subTest(what=what):
                guard=self.make_guard();marker=self.marker()
                volume={'Name':module.CONTAINER,'Driver':'local','Scope':'local','CreatedAt':'FOREIGN'} if what=='volume' else None
                networks={'bridge':'old-bridge','host':'foreign-host','none':'none-id'} if what=='network' else marker['networks']
                with patch.object(guard,'lima',return_value={'status':'Running'}), patch.object(guard,'select_socket'), patch.object(guard,'engine',return_value='owned-engine'), patch.object(guard,'volume',return_value=volume), patch.object(guard,'containers',return_value=None), patch.object(guard,'networks',return_value=networks), patch.object(guard,'command') as command:
                    with self.assertRaises(module.Refused):guard.verify(marker)
                    command.assert_not_called()
    def test_restart_allows_only_replaced_bridge_id_with_identical_shape(self):
        for what in ['valid','foreign-engine','foreign-volume','live-container','foreign-host','foreign-none','extra-network','bridge-shape']:
            with self.subTest(what=what):
                guard=self.make_guard();marker=self.marker();original=copy.deepcopy(marker)
                networks={'bridge':'new-bridge','host':'host-id','none':'none-id'}
                if what=='foreign-host':networks['host']='different'
                if what=='foreign-none':networks['none']='different'
                if what=='extra-network':networks['unowned']='other'
                shape=copy.deepcopy(marker['bridge_shape'])
                if what=='bridge-shape':shape['Driver']='macvlan'
                with patch.object(guard,'pins'), patch.object(guard,'lock'), patch.object(guard,'load',side_effect=[marker,marker]), patch.object(guard,'lima',side_effect=[{'status':'Stopped'},{'status':'Running'}]), patch.object(guard,'command') as command, patch.object(guard,'select_socket'), patch.object(guard,'engine',return_value='foreign' if what=='foreign-engine' else 'owned-engine'), patch.object(guard,'volume',return_value={'Name':module.CONTAINER} if what=='foreign-volume' else None), patch.object(guard,'containers',return_value={'Id':'unowned'} if what=='live-container' else None), patch.object(guard,'networks',return_value=networks), patch.object(guard,'bridge_shape',return_value=shape), patch.object(guard,'save') as save:
                    if what=='valid':
                        guard.run('start-engine');save.assert_called_once();self.assertEqual(marker['networks']['bridge'],'new-bridge')
                    else:
                        with self.assertRaises(module.Refused):guard.run('start-engine')
                        save.assert_not_called();self.assertEqual(marker,original)
                    self.assertEqual(command.call_count,1)
                    self.assertEqual(command.call_args.args[:2],('colima','start'))
    def test_engine_commands_do_not_inherit_remote_context_or_tokens(self):
        calls=[]
        def runner(argv,env):calls.append((argv,env));return 'ok'
        guard=self.make_guard(runner=runner);guard.socket=pathlib.Path('/synthetic/owned.sock')
        with patch.dict('os.environ',{'DOCKER_CONTEXT':'foreign-context','SUPABASE_ACCESS_TOKEN':'SECRET_CANARY'},clear=False):
            self.assertEqual(guard.command('docker','ps',docker=True),'ok')
        env=calls[0][1];self.assertEqual(env['DOCKER_HOST'],'unix:///synthetic/owned.sock')
        self.assertEqual(env['HOME'],str(self.root / 'home'))
        self.assertEqual(env['DOCKER_CONFIG'],str(self.root / 'd'))
        self.assertNotIn('DOCKER_CONTEXT',env);self.assertNotIn('SUPABASE_ACCESS_TOKEN',env)
        self.assertNotIn('SECRET_CANARY',str(env))
        guard.command('supabase','status',docker=True)
        guard.command('limactl','list')
        for _,child_env in calls:
            self.assertEqual(child_env['HOME'],str(self.root / 'home'))
            self.assertNotIn('DOCKER_CONTEXT',child_env)
            self.assertNotIn('SUPABASE_ACCESS_TOKEN',child_env)
    def test_bridge_rejects_nonempty_endpoints_and_labels(self):
        base={'Name':'bridge','Driver':'bridge','Scope':'local','Containers':{},'Labels':{},'Options':{'com.docker.network.bridge.default_bridge':'true'}}
        for key,value in [('Containers',{'foreign':{}}),('Labels',{'foreign':'true'}),('Driver','macvlan')]:
            guard=self.make_guard();network=copy.deepcopy(base);network[key]=value
            with patch.object(guard,'inspect',return_value=network):
                with self.assertRaises(module.Refused):guard.bridge_shape()

if __name__=='__main__':unittest.main()
