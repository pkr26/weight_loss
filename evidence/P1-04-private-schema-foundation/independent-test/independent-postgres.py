from pathlib import Path
import importlib.util,os,subprocess,uuid
root=Path('/tmp/p1-private-schema-independent.dRBgB5');p=root/'backend/scripts/local_backend.py';spec=importlib.util.spec_from_file_location('g',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
g=m.Guard();g.pins();g.lock();marker=g.load();item=g.verify(marker);assert item and item['State']['Health']['Status']=='healthy'
env=g.task_env();env['DOCKER_HOST']='unix://'+str(g.socket)
base=[str(g.tools/'bin/docker'),'exec','-i',item['Id'],'/usr/bin/env','-i','PATH=/usr/bin:/bin','/usr/bin/psql','-X','--host=/var/run/postgresql','--port=5432','--no-password','--quiet','--tuples-only','--no-align','--set=ON_ERROR_STOP=1','--username=postgres']
def query(db,sql):return subprocess.run(base+['--dbname='+db],env=env,input=sql,text=True,capture_output=True)
def assert_ok(result,label):
 if result.returncode:
  print(label,'FAILED exit',result.returncode,'reason:',result.stderr.strip()[:600]);raise RuntimeError(label)
def count_absence(db):
 r=query(db,"SELECT (EXISTS (SELECT 1 FROM pg_roles WHERE rolname='weight_loss_private_owner'))::int || '|' || (EXISTS (SELECT 1 FROM pg_namespace WHERE nspname IN ('health','control')))::int;")
 assert_ok(r,'absence');return r.stdout.strip()
assert count_absence('postgres')=='0|0'
name='independent_schema_'+uuid.uuid4().hex[:16];nonce='synthetic-independent-'+uuid.uuid4().hex
r=query('postgres',"SELECT count(*) FROM pg_database WHERE datname='"+name+"';");assert_ok(r,'database collision query');assert r.stdout.strip()=='0'
created=False;tagged=False
try:
 r=query('postgres','CREATE DATABASE "'+name+'";');assert_ok(r,'create test database');created=True
 r=query('postgres','COMMENT ON DATABASE "'+name+'" IS \''+nonce+'\';');assert_ok(r,'tag test database');tagged=True
 r=query('postgres',"SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname='"+name+"';");assert_ok(r,'verify database tag');assert r.stdout.strip()==nonce
 print('Synthetic uniquely named database created and ownership-tagged:',True)
 assert count_absence(name)=='0|0'
 migration=(root/'backend/supabase/migrations/20261130000000_private_schema_foundation.sql').read_text();checks=(root/'independent_private_schema_checks.sql').read_text()
 r=query(name,'BEGIN;\n'+migration+'\n'+checks+'\nROLLBACK;\n');assert_ok(r,'independent privilege checks');print('Owner, schema/table/sequence/function/type ACL and direct role denial checks:',True)
 assert count_absence(name)=='0|0' and count_absence('postgres')=='0|0';print('Transaction rollback left no private schema/owner role:',True)
 r=query(name,'BEGIN;\n'+migration+'\nSELECT 1/0;\n');assert r.returncode != 0 and 'division by zero' in r.stderr;assert count_absence(name)=='0|0';print('Injected SQL failure rolls back migration:',True)
 for schema in ('health','control'):
  r=query(name,'BEGIN;\nCREATE SCHEMA '+schema+';\n'+migration+'\n');assert r.returncode != 0 and 'already exists' in r.stderr;assert count_absence(name)=='0|0';print('Existing '+schema+' schema collision rejected and rolled back:',True)
 r=query(name,'BEGIN; CREATE ROLE weight_loss_private_owner NOLOGIN;\n'+migration+'\n');assert r.returncode != 0 and 'already exists' in r.stderr;assert count_absence(name)=='0|0';print('Existing owner role collision rejected and rolled back:',True)
 r=query(name,'BEGIN;\n'+migration+'\n'+migration+'\n');assert r.returncode != 0 and 'already exists' in r.stderr;assert count_absence(name)=='0|0';print('Repeated migration rejected and rolled back:',True)
finally:
 if created:
  r=query('postgres',"SELECT coalesce(shobj_description(oid,'pg_database'),'') FROM pg_database WHERE datname='"+name+"';")
  assert_ok(r,'cleanup ownership check')
  if tagged and r.stdout.strip()!=nonce:raise RuntimeError('Test database ownership tag changed; refusing cleanup')
  r=query('postgres','DROP DATABASE "'+name+'";');assert_ok(r,'drop owned test database')
  r=query('postgres',"SELECT count(*) FROM pg_database WHERE datname='"+name+"';");assert_ok(r,'cleanup verification');assert r.stdout.strip()=='0'
  print('Only ownership-verified synthetic database dropped:',True)
assert count_absence('postgres')=='0|0';print('Postgres baseline has no private schema/owner residue:',True)
