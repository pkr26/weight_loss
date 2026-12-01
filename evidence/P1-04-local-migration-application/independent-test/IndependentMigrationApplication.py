from pathlib import Path
import importlib.util,os,subprocess,sys,time,uuid
root=Path(sys.argv[1]).resolve();scripts=root/'backend/scripts';sys.path.insert(0,str(scripts))
import local_backend as m
spec=importlib.util.spec_from_file_location('application',scripts/'apply-local-migrations.py');app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
g=m.Guard();g.pins();g.lock();marker=g.load();item=g.verify(marker);assert item is not None and item['State']['Health']['Status']=='healthy'
image=g.inspect('image',m.IMAGE);assert image.get('Id')==m.IMAGE_CONFIG_ID
assert not image.get('Config',{}).get('Volumes'), 'Image declares automatic volumes; refusing to create test container'
name='p1-migration-test-'+uuid.uuid4().hex[:20];nonce=uuid.uuid4().hex;created=False
try:
    cid=g.docker('run','--pull=never','--detach','--name',name,'--label','independent.test.owner='+nonce,'--network','none','--read-only','--tmpfs','/tmp:rw,exec,size=128m,mode=1777','--user','postgres','--entrypoint','/bin/sleep',m.IMAGE,'600')
    created=True;test_container=g.inspect('container',name)
    assert test_container['Id']==cid and test_container['Config']['Labels']['independent.test.owner']==nonce
    assert test_container['HostConfig']['NetworkMode']=='none' and not test_container['HostConfig']['PortBindings']
    assert not any(x.get('Type') in ('bind','volume') for x in test_container.get('Mounts',[]))
    print('Own temporary container has no network, published port, bind or volume:',True)
    g.docker('exec',cid,'/bin/mkdir','-m','700','/tmp/independent-pg')
    g.docker('exec',cid,'/nix/var/nix/profiles/default/bin/initdb','-D','/tmp/independent-pg','--auth=trust','--locale=C','--encoding=UTF8')
    g.docker('exec',cid,'/nix/var/nix/profiles/default/bin/pg_ctl','-D','/tmp/independent-pg','-l','/tmp/independent-pg.log','-o','-k /tmp -p 55433 -c listen_addresses=', '-w','start')
    env=g.task_env();env['DOCKER_HOST']='unix://'+str(g.socket)
    base=[str(g.tools/'bin/docker'),'exec','-i',cid,'/usr/bin/env','-i','PATH=/usr/bin:/bin','/usr/bin/psql','-X','--host=/tmp','--port=55433','--no-password','--quiet','--tuples-only','--no-align','--set=ON_ERROR_STOP=1','--username=postgres','--dbname=postgres']
    def query(sql):return subprocess.run(base,env=env,input=sql,text=True,capture_output=True)
    def ok(sql,label):
        r=query(sql)
        if r.returncode:print(label,'FAILED:',r.stderr.strip()[:500]);raise RuntimeError(label)
        return r.stdout.strip()
    def expect_fail(sql,needle,label):
        r=query(sql)
        if not (r.returncode != 0 and needle in r.stderr):print(label,'FAILED unexpected outcome:',r.stderr.strip()[:500]);raise RuntimeError(label)
    ok('CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE independent_external NOLOGIN;','bootstrap roles')
    migration=app.migration_bytes();statement=app.application_statement(migration)
    absence="SELECT (EXISTS(SELECT 1 FROM pg_roles WHERE rolname='weight_loss_private_owner'))::int || '|' || (EXISTS(SELECT 1 FROM pg_namespace WHERE nspname IN ('health','control','weight_loss_migration_history')))::int;"
    assert ok(absence,'initial absence')=='0|0'
    needle='CREATE SCHEMA weight_loss_migration_history AUTHORIZATION weight_loss_private_owner;'
    assert statement.count(needle)==1
    injected=statement.replace(needle,"RAISE EXCEPTION 'synthetic-injected-failure';\n        "+needle)
    expect_fail('BEGIN; SET LOCAL search_path=pg_catalog;\n'+injected+'\nCOMMIT;','synthetic-injected-failure','injected failure')
    assert ok(absence,'failed first apply rollback')=='0|0';print('Injected failure leaves no owner/schema/ledger:',True)
    expect_fail('BEGIN; CREATE SCHEMA health; SET LOCAL search_path=pg_catalog;\n'+statement+'\nCOMMIT;','WLP01' if False else 'Private owner identity','preexisting schema')
    assert ok(absence,'preexisting schema rollback')=='0|0';print('Preexisting private schema refused and rolled back:',True)
    def apply():return ok("BEGIN; SET LOCAL search_path=pg_catalog;\n"+statement+"\nSELECT pg_catalog.current_setting('weight_loss.migration_result'); COMMIT;",'apply')
    assert apply()=='applied';print('Fresh migration first application:',True)
    assert apply()=='unchanged';print('Exact repeat is no-op:',True)
    for role in ('anon','authenticated','independent_external'):
        privileges=ok("SELECT has_type_privilege('"+role+"','weight_loss_migration_history.applied','USAGE')::int || '|' || has_type_privilege('"+role+"','weight_loss_migration_history._applied','USAGE')::int;",'type effective privilege')
        assert privileges=='0|0', (role,privileges)
    print('Row and delegated array types deny all three external roles:',True)
    delegated=ok("BEGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON TYPE weight_loss_migration_history.applied TO independent_external; RESET ROLE; SELECT has_type_privilege('independent_external','weight_loss_migration_history.applied','USAGE')::int || '|' || has_type_privilege('independent_external','weight_loss_migration_history._applied','USAGE')::int; ROLLBACK;",'delegated array privilege')
    assert delegated=='1|1',delegated
    print('PostgreSQL array rights delegate to row type in this probe:',True)
    ledger=ok('SELECT migration_id || \'|\' || checksum FROM weight_loss_migration_history.applied;','ledger')
    assert ledger==app.MIGRATION_ID+'|'+app.MIGRATION_SHA256
    cases=[
      ('checksum conflict',"UPDATE weight_loss_migration_history.applied SET checksum='synthetic-conflict';"),
      ('unexpected ledger row',"INSERT INTO weight_loss_migration_history.applied VALUES ('unexpected','synthetic');"),
      ('third-role schema grant','GRANT USAGE ON SCHEMA health TO independent_external;'),
      ('PUBLIC schema grant','GRANT USAGE ON SCHEMA control TO PUBLIC;'),
      ('third-role ledger table grant','GRANT SELECT ON weight_loss_migration_history.applied TO independent_external;'),
      ('third-role ledger column grant','GRANT SELECT(checksum) ON weight_loss_migration_history.applied TO independent_external;'),
      ('third-role default function grant','ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO independent_external;'),
      ('PUBLIC default function grant','ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO PUBLIC;'),
      ('third-role row-type grant','GRANT USAGE ON TYPE weight_loss_migration_history.applied TO independent_external;'),
      ('PUBLIC row-type grant','GRANT USAGE ON TYPE weight_loss_migration_history.applied TO PUBLIC;'),
    ]
    for label,setup in cases:
        sql='BEGIN; SET LOCAL ROLE weight_loss_private_owner; '+setup+' RESET ROLE; SET LOCAL search_path=pg_catalog;\n'+statement+'\nCOMMIT;'
        r=query(sql)
        if not r.returncode:raise RuntimeError('Drift unexpectedly accepted: '+label)
        assert apply()=='unchanged';assert ok('SELECT migration_id || \'|\' || checksum FROM weight_loss_migration_history.applied;','ledger repeat')==ledger
        print('Drift rejected and rollback verified:',label)
    # PostgreSQL normally delegates array type grants to the element type; test direct command explicitly.
    direct=query('BEGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON TYPE weight_loss_migration_history._applied TO independent_external; ROLLBACK;')
    print('Direct array-type GRANT accepted:',direct.returncode==0)
    if direct.returncode != 0:print('Direct array-type GRANT rejected by PostgreSQL:', 'array' in direct.stderr.lower())
    assert apply()=='unchanged'
    for label,acl in [('third-role array catalog grant','independent_external=U/weight_loss_private_owner'),('PUBLIC array catalog grant','=U/weight_loss_private_owner')]:
        mutation="SET LOCAL allow_system_table_mods = on; UPDATE pg_catalog.pg_type SET typacl=ARRAY['"+acl+"'::pg_catalog.aclitem] WHERE oid=(SELECT t.typarray FROM pg_catalog.pg_type t JOIN pg_catalog.pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname='weight_loss_migration_history' AND t.typname='applied');"
        r=query('BEGIN; '+mutation+' SET LOCAL search_path=pg_catalog;\n'+statement+'\nCOMMIT;')
        if r.returncode != 0 and 'Migration ledger type identity or grant mismatch' in r.stderr:
            print('Array catalog ACL tamper rejected and rolled back:',label)
        else:
            print('Array catalog ACL tamper diagnostic unexpected:',label, r.stderr.strip()[:300]);raise RuntimeError(label)
        assert apply()=='unchanged'
    locker=subprocess.Popen(base,env=env,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
    try:
        locker.stdin.write("BEGIN; SELECT pg_catalog.pg_advisory_xact_lock(1471981331,402691); SELECT pg_catalog.pg_sleep(4); ROLLBACK;\n")
        locker.stdin.close()
        held=False
        for _ in range(30):
            attempt=ok("SELECT pg_catalog.pg_try_advisory_xact_lock(1471981331,402691);",'lock probe')
            if attempt=='f': held=True;break
            time.sleep(.05)
        assert held, 'advisory lock not acquired by test session'
        expect_fail("BEGIN; SET LOCAL search_path=pg_catalog; SET LOCAL lock_timeout='250ms';\n"+statement+"\nCOMMIT;",'lock timeout','concurrent lock')
        print('Concurrent application waits on advisory lock:',True)
    finally:
        try:locker.wait(timeout=8)
        except subprocess.TimeoutExpired:locker.terminate();locker.wait(timeout=3)
    assert apply()=='unchanged'
    repair_spec=importlib.util.spec_from_file_location('independent_repair',scripts/'repair-local-ledger-type-acl.py')
    repair=importlib.util.module_from_spec(repair_spec);repair_spec.loader.exec_module(repair)
    row_oid="(SELECT c.reltype FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='weight_loss_migration_history' AND c.relname='applied')"
    initial_acl="BEGIN; SET LOCAL allow_system_table_mods=on; UPDATE pg_catalog.pg_type SET typacl=NULL WHERE oid="+row_oid+"; COMMIT;"
    ok(initial_acl,'simulate historical type ACL')
    effective="SELECT has_type_privilege('anon','weight_loss_migration_history.applied','USAGE')::int || '|' || has_type_privilege('anon','weight_loss_migration_history._applied','USAGE')::int;"
    assert ok(effective,'historical privileges')=='1|1'
    expect_fail('BEGIN; SET LOCAL search_path=pg_catalog;\n'+repair.PRECONDITION_AND_REVOKE+'\nSELECT 1/0;','division by zero','repair injected failure')
    assert ok(effective,'repair rollback privilege state')=='1|1';print('Injected repair failure preserves pre-repair state:',True)
    repaired=ok('BEGIN; SET LOCAL search_path=pg_catalog;\n'+repair.PRECONDITION_AND_REVOKE+'\n'+statement+"\nSELECT pg_catalog.current_setting('weight_loss.migration_result'); COMMIT;",'repair and audit')
    assert repaired=='unchanged' and ok(effective,'repaired privileges')=='0|0';print('Exact pre-repair state corrected and audited atomically:',True)
    expect_fail('BEGIN; SET LOCAL search_path=pg_catalog;\n'+repair.PRECONDITION_AND_REVOKE+'\nCOMMIT;','not in the exact pre-repair type state','repeat repair')
    assert ok(effective,'post-repair privileges')=='0|0';print('Repeated repair refused without changing corrected state:',True)
finally:
    if created:
        info=g.inspect('container',name)
        if info['Id']!=cid or info['Config']['Labels'].get('independent.test.owner')!=nonce:
            raise RuntimeError('Test container identity changed; refusing cleanup')
        g.docker('rm','--force',cid);print('Only own isolated test container removed:',True)
    assert g.verify(marker) is not None
    print('Recorded task database and engine still verified:',True)
