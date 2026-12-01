#!/usr/bin/env python3
"""Accidental-resource isolation for a synthetic local database, not a same-user security boundary."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import stat
import subprocess
import sys
import tempfile
import time

BACKEND = Path(__file__).resolve().parents[1]
ROOT = Path('/tmp/wlp1final')
TOOLS = Path('/tmp/wlp1-toolchain')
PROFILE = 'wlp1final'
PROJECT = 'weight-loss-p1-isolated'
CONTAINER = 'supabase_db_' + PROJECT
IMAGE = 'public.ecr.aws/supabase/postgres:17.6.1.171'
REPOSITORY = 'public.ecr.aws/supabase/postgres'
MANIFEST_DIGEST = 'sha256:658d1c9b09ae4f61b8e95087b6859181b4b7d6940d769cf7b605609c8aad43e9'
IMAGE_CONFIG_ID = 'sha256:658d1c9b09ae4f61b8e95087b6859181b4b7d6940d769cf7b605609c8aad43e9'
PINS = {
 'docker': '03a3ffd8b6966ca34a4c62f0479e61cbe2846900a2a14acdd557f8535a2f4b77',
 'supabase': '8bcf9b109b24094feaf89e35c2d10d01d3dde50cc2a960116bd151537c2908c4',
 'colima': '980ad8bf61a4ca370243f4cb41401a61276dcd2c2502bee7b9b86f9250169f34',
 'limactl': 'f19a4fca3875e1017a5285672be4a62699c1e55918fb6a7afce86a14199e10d9',
}
EXCLUDE = 'gotrue,realtime,storage-api,imgproxy,kong,mailpit,postgrest,postgres-meta,studio,edge-runtime,logflare,vector,supavisor'

class Refused(Exception):
    pass

def require(condition, message):
    if not condition:
        raise Refused(message)

def digest(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()

def safe_path(path, kind, mode=None):
    """Validate a task-owned path without following its final component."""
    try:
        s = path.lstat()
    except OSError:
        raise Refused('Required task identity path is unavailable.') from None
    require(s.st_uid == os.getuid() and kind(s.st_mode), 'Unsafe task identity path.')
    require((s.st_mode & 0o022) == 0, 'Unsafe task identity permissions.')
    if mode is not None:
        require(stat.S_IMODE(s.st_mode) == mode, 'Unsafe task identity permissions.')
    return s

def invoke(argv, env, **kwargs):
    return subprocess.run(argv, env=env, text=True, capture_output=True, check=True, **kwargs).stdout

class Guard:
    # Paths and runner are injectable only by an in-process test, never through CLI/env.
    def __init__(self, root=ROOT, home=None, tools=TOOLS, backend=BACKEND, runner=invoke):
        self.root = Path(root)
        self.home = Path.home() if home is None else Path(home)
        self.tools = Path(tools)
        self.backend = Path(backend).resolve()
        self.runner = runner
        self.marker = self.root / 'owner.json'
        self.lock_fd = None
        self.socket = None
        self.env = {'HOME': str(self.home), 'PATH': str(self.tools / 'bin') + ':/usr/bin:/bin:/usr/sbin:/sbin',
                    'LIMA_HOME': str(self.root / 'l'), 'DOCKER_CONFIG': str(self.root / 'd'),
                    'XDG_CONFIG_HOME': str(self.root / 'xdg-config'), 'XDG_CACHE_HOME': str(self.root / 'xdg-cache')}

    def pins(self, image=False):
        require(digest(self.backend / 'supabase/config.toml') == '2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42', 'Local configuration does not match its pin.')
        require(not os.path.lexists(self.backend / 'supabase/.temp/project-ref'), 'Linked remote projects are not permitted.')
        for name, expected in PINS.items():
            require(digest(self.tools / 'bin' / name) == expected, 'A required local file does not match its pin.')
        if image:
            require(digest(self.tools / 'colima-docker.raw.gz', 'sha512') == '32242674b046b5057e60c4aba334b51e3665f05412cda89ed081cc2de153ae5c41f6b105b5c442cbe48d78e2cc21e9ba1950e406b6fb4fc2fd1dd2259240abbd', 'VM image does not match its pin.')

    def lock(self):
        safe_path(self.root, stat.S_ISDIR, 0o700)
        fd = os.open(self.root / '.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid() and stat.S_IMODE(s.st_mode) == 0o600, 'Unsafe task lock.')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            raise Refused('Another task operation is running.') from None
        self.lock_fd = fd

    def task_env(self):
        safe_path(self.root, stat.S_ISDIR, 0o700)
        safe_path(self.root / 'home', stat.S_ISDIR, 0o700)
        return dict(self.env, HOME=str(self.root / 'home'))

    def command(self, name, *args, docker=False):
        env = dict(self.env) if name == 'colima' else self.task_env()
        if docker:
            require(self.socket is not None, 'Task socket unavailable.')
            env['DOCKER_HOST'] = 'unix://' + str(self.socket)
        try:
            return self.runner([str(self.tools / 'bin' / name), *args], env)
        except (OSError, subprocess.CalledProcessError):
            raise Refused('A local task command failed; inspect task resources manually.') from None

    def lima(self):
        result = self.command('limactl', 'list', '--json')
        entries = [json.loads(line) for line in result.splitlines() if line.strip()]
        require(len(entries) == 1 and entries[0].get('name') == 'colima-' + PROFILE, 'Unexpected VM profile; manual inspection required.')
        item = entries[0]
        require(Path(item['dir']).resolve() == (self.root / 'l' / ('colima-' + PROFILE)).resolve(), 'VM directory identity mismatch.')
        config = item['config']
        require(config.get('vmType') == 'vz' and not config.get('mounts') and not config.get('ssh', {}).get('forwardAgent'), 'VM configuration is unsafe.')
        forwards = config.get('portForwards', [])
        require(all(f.get('ignore') or (f.get('guestSocket') and f.get('hostSocket')) for f in forwards), 'Unexpected VM port forwarding.')
        return item

    def vm_identity(self):
        for path in (self.root / 'l', self.root / 'l' / ('colima-' + PROFILE)):
            safe_path(path, stat.S_ISDIR)
        path = self.root / 'l' / ('colima-' + PROFILE) / 'vz-identifier'
        safe_path(path, stat.S_ISREG)
        return digest(path)

    def select_socket(self):
        options = [self.home / '.colima' / PROFILE / 'docker.sock', self.root / 'xdg-config/colima' / PROFILE / 'docker.sock']
        existing = [p for p in options if os.path.lexists(p)]
        require(len(existing) == 1, 'Task socket missing or ambiguous.')
        p = existing[0]
        if p == options[0]:
            safe_path(self.home / '.colima', stat.S_ISDIR)
        else:
            safe_path(self.root / 'xdg-config', stat.S_ISDIR)
            safe_path(self.root / 'xdg-config/colima', stat.S_ISDIR)
        safe_path(p.parent, stat.S_ISDIR)
        safe_path(p, stat.S_ISSOCK)
        self.socket = p

    def docker(self, *args):
        return self.command('docker', *args, docker=True).strip()

    def inspect(self, kind, name):
        data = json.loads(self.docker(kind, 'inspect', name))
        require(len(data) == 1, 'Unexpected resource inspection result.')
        return data[0]

    def engine(self):
        value = json.loads(self.docker('info', '--format', '{{json .}}'))
        require(value.get('Name') == 'colima-' + PROFILE and value.get('ServerVersion') == '29.5.2' and value.get('ID'), 'Unexpected Docker engine.')
        return value['ID']

    def networks(self):
        names = self.docker('network', 'ls', '--format', '{{.Name}}').splitlines()
        return {name: self.inspect('network', name)['Id'] for name in names}

    def bridge_shape(self):
        bridge = self.inspect('network', 'bridge')
        require(bridge.get('Name') == 'bridge' and bridge.get('Driver') == 'bridge' and bridge.get('Scope') == 'local' and not bridge.get('Containers') and not bridge.get('Labels') and bridge.get('Options', {}).get('com.docker.network.bridge.default_bridge') == 'true', 'Unexpected built-in bridge; manual inspection required.')
        return {key: bridge.get(key) for key in ('Name', 'Driver', 'Scope', 'Internal', 'Attachable', 'EnableIPv6', 'Ingress', 'ConfigOnly', 'IPAM', 'Options')}

    def volume(self):
        names = self.docker('volume', 'ls', '--format', '{{.Name}}').splitlines()
        require(not names or names == [CONTAINER], 'Unexpected task volume; manual inspection required.')
        if not names:
            return None
        v = self.inspect('volume', CONTAINER)
        keys = ('Name', 'Driver', 'Scope', 'CreatedAt', 'Labels', 'Options')
        return {key: v.get(key) for key in keys}

    def containers(self):
        names = self.docker('ps', '-a', '--format', '{{.Names}}').splitlines()
        require(not names or names == [CONTAINER], 'Unexpected task container; manual inspection required.')
        if not names:
            return None
        item = self.inspect('container', CONTAINER)
        labels = item['Config']['Labels']
        require(labels.get('com.supabase.cli.project') == PROJECT and labels.get('com.supabase.cli.workdir') == str(self.backend) and item['Image'] == IMAGE_CONFIG_ID, 'Database container identity mismatch.')
        return item

    def load(self):
        safe_path(self.marker, stat.S_ISREG, 0o600)
        with self.marker.open() as stream:
            marker = json.load(stream)
        root = safe_path(self.root, stat.S_ISDIR, 0o700)
        require(marker.get('version') == 1 and marker.get('uid') == os.getuid() and marker.get('root') == [root.st_dev, root.st_ino] and marker.get('profile') == PROFILE, 'Task ownership marker mismatch.')
        require(marker.get('vm') == self.vm_identity(), 'Task VM identity changed.')
        return marker

    def save(self, marker, initial=False):
        data = (json.dumps(marker, sort_keys=True, separators=(',', ':')) + '\n').encode()
        if initial:
            fd = os.open(self.marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data); stream.flush(); os.fsync(stream.fileno())
        else:
            fd, path = tempfile.mkstemp(prefix='.owner-', dir=self.root)
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(data); stream.flush(); os.fsync(stream.fileno())
                os.replace(path, self.marker)
            finally:
                if os.path.lexists(path): os.unlink(path)
        fd = os.open(self.root, os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)

    def verify(self, marker):
        require(self.lima()['status'] == 'Running', 'Task VM is not running.')
        self.select_socket()
        require(self.engine() == marker['engine'], 'Task engine identity changed.')
        actual_volume = self.volume()
        require(actual_volume == marker['volume'], 'Task volume identity mismatch; manual inspection required.')
        item = self.containers()
        require((item['Id'] if item else None) == marker['container'], 'Task container identity mismatch; manual inspection required.')
        expected_networks = dict(marker['networks'])
        if marker['network'] is not None:
            expected_networks['supabase_network_' + PROJECT] = marker['network']
        require(self.networks() == expected_networks, 'Task network identity mismatch; manual inspection required.')
        return item

    def create(self):
        self.pins(image=True)
        if os.path.lexists(self.home / '.colima'):
            safe_path(self.home / '.colima', stat.S_ISDIR)
        paths = [self.root, self.home / '.colima' / PROFILE, self.root / 'xdg-config/colima' / PROFILE]
        require(all(not os.path.lexists(p) for p in paths), 'Task profile already exists; manual inspection required.')
        os.mkdir(self.root, 0o700)
        self.lock()
        os.mkdir(self.root / 'home', 0o700)
        # Recheck after claiming the name and before starting any VM.
        require(not os.path.lexists(self.home / '.colima' / PROFILE), 'Task profile already exists; manual inspection required.')
        self.command('colima', 'start', '--profile', PROFILE, '--activate=false', '--template=false', '--ssh-config=false', '--ssh-agent=false', '--mount', 'none', '--port-forwarder', 'none', '--cpus', '2', '--memory', '3', '--disk', '20', '--root-disk', '20', '--vm-type', 'vz', '--runtime', 'docker', '--binfmt=false', '--disk-image', str(self.tools / 'colima-docker.raw.gz'))
        require(self.lima()['status'] == 'Running', 'Fresh task VM failed to start.')
        vm = self.vm_identity()
        self.select_socket()
        engine = self.engine()
        require(self.volume() is None and self.containers() is None, 'Fresh engine contains resources; manual inspection required.')
        networks = self.networks()
        require(set(networks) == {'bridge', 'host', 'none'}, 'Fresh engine contains unexpected networks.')
        bridge_shape = self.bridge_shape()
        root = safe_path(self.root, stat.S_ISDIR, 0o700)
        self.save({'version': 1, 'uid': os.getuid(), 'root': [root.st_dev, root.st_ino], 'profile': PROFILE, 'nonce': secrets.token_hex(32), 'vm': vm, 'engine': engine, 'volume': None, 'container': None, 'network': None, 'networks': networks, 'bridge_shape': bridge_shape}, initial=True)
        print('Fresh task engine created and recorded.')

    def image(self, marker):
        require(marker['container'] is None, 'Stop the task database first.')
        self.command('docker', 'pull', REPOSITORY + '@' + MANIFEST_DIGEST, docker=True)
        self.verify(marker)
        self.command('docker', 'tag', REPOSITORY + '@' + MANIFEST_DIGEST, IMAGE, docker=True)
        self.verify_image()
        print('Pinned synthetic database image is available.')

    def verify_image(self):
        image = self.inspect('image', IMAGE)
        require(image['Id'] == IMAGE_CONFIG_ID and REPOSITORY + '@' + MANIFEST_DIGEST in (image.get('RepoDigests') or []), 'Database image does not match its pins.')

    def start(self, marker):
        require(marker['container'] is None, 'Task database already exists.')
        self.verify_image()
        ssh = self.root / 'l' / ('colima-' + PROFILE) / 'ssh.config'
        safe_path(ssh, stat.S_ISREG)
        with socket.socket() as probe:
            try: probe.bind(('127.0.0.1', 55422))
            except OSError: raise Refused('The task database port is already in use.') from None
        tunnel = subprocess.Popen(['/usr/bin/ssh', '-F', str(ssh), '-o', 'ExitOnForwardFailure=yes', '-o', 'ControlMaster=no', '-o', 'ControlPath=none', '-N', '-L', '127.0.0.1:55422:127.0.0.1:55422', 'lima-colima-' + PROFILE], env=self.task_env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                require(tunnel.poll() is None, 'Could not establish task loopback tunnel.')
                time.sleep(.1)
                if subprocess.run(['/usr/sbin/lsof', '-nP', '-a', '-p', str(tunnel.pid), '-iTCP:55422', '-sTCP:LISTEN', '-t'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0: break
            else: raise Refused('Task loopback tunnel timed out.')
            self.command('supabase', 'start', '--exclude', EXCLUDE, '--workdir', str(self.backend), docker=True)
        finally:
            tunnel.terminate(); tunnel.wait()
        item = self.containers()
        volume = self.volume()
        require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is unhealthy; manual inspection required.')
        require(volume is not None and volume['Name'] == CONTAINER and volume['Driver'] == 'local' and volume['Scope'] == 'local' and (volume['Labels'] or {}).get('com.supabase.cli.project') == PROJECT, 'Unexpected created volume; manual inspection required.')
        require(marker['volume'] is None or marker['volume'] == volume, 'Task volume changed; manual inspection required.')
        networks = self.networks()
        network_name = 'supabase_network_' + PROJECT
        require(set(networks) == set(marker['networks']) | {network_name} and all(networks[k] == v for k, v in marker['networks'].items()), 'Unexpected network; manual inspection required.')
        network = self.inspect('network', network_name)
        require((network.get('Labels') or {}).get('com.supabase.cli.project') == PROJECT, 'Unexpected network label; manual inspection required.')
        marker.update(volume=volume, container=item['Id'], network=networks[network_name])
        self.save(marker)
        print('Synthetic database started; host loopback tunnel closed.')

    def run(self, operation):
        if operation == 'create-engine': return self.create()
        self.pins()
        self.lock()
        marker = self.load()
        if operation == 'start-engine':
            require(marker['container'] is None and marker['network'] is None and self.lima()['status'] == 'Stopped', 'Task VM is not cleanly stopped.')
            self.command('colima', 'start', '--profile', PROFILE, '--activate=false')
            require(self.load() == marker and self.lima()['status'] == 'Running', 'Task VM identity changed.')
            self.select_socket()
            require(self.engine() == marker['engine'] and self.volume() == marker['volume'] and self.containers() is None, 'Task resources changed; manual inspection required.')
            networks = self.networks()
            require(set(networks) == {'bridge', 'host', 'none'} and all(networks[k] == marker['networks'][k] for k in ('host', 'none')) and self.bridge_shape() == marker['bridge_shape'], 'Task network identity mismatch; manual inspection required.')
            marker['networks'] = networks
            self.save(marker)
            print('Verified task engine started.')
            return
        item = self.verify(marker)
        if operation == 'image': return self.image(marker)
        if operation == 'start': return self.start(marker)
        if operation == 'status':
            require(item is not None, 'Task database is not running.')
            print('Task database status:', item['State']['Health']['Status'])
        elif operation == 'smoke':
            require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is not healthy.')
            require(self.docker('exec', CONTAINER, 'psql', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-tAc', "select current_setting('server_version_num'), 1 as synthetic_bootstrap_check;") == '170006|1', 'Synthetic check failed.')
            print('Synthetic database check passed (PostgreSQL 17.6).')
        elif operation == 'stop':
            require(item is not None, 'Task database is not running.')
            self.command('supabase', 'stop', '--project-id', PROJECT, '--workdir', str(self.backend), docker=True)
            require(self.containers() is None and self.volume() == marker['volume'] and self.networks() == marker['networks'], 'Task shutdown differs from expected; manual inspection required.')
            marker.update(container=None, network=None)
            self.save(marker)
            print('Synthetic database stopped; verified volume retained.')
        elif operation == 'stop-engine':
            require(item is None, 'Stop the database before stopping the task engine.')
            self.command('colima', 'stop', '--profile', PROFILE)
            print('Task engine stopped.')
        else: raise Refused('Usage: local-db.sh create-engine|start-engine|image|start|status|smoke|stop|stop-engine')

if __name__ == '__main__':
    try:
        require(len(sys.argv) == 2, 'Usage: local-db.sh create-engine|start-engine|image|start|status|smoke|stop|stop-engine')
        Guard().run(sys.argv[1])
    except (Refused, OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(str(error) if isinstance(error, Refused) else 'Task verification failed; manual inspection required.', file=sys.stderr)
        sys.exit(1)
