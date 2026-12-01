-- Synthetic verification, executed inside a single transaction on a dedicated test database.
DO $test$
DECLARE role_row record;
BEGIN
  SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolreplication, rolbypassrls
    INTO role_row FROM pg_roles WHERE rolname = 'weight_loss_private_owner';
  IF NOT FOUND OR role_row.rolcanlogin OR role_row.rolsuper OR role_row.rolcreatedb
     OR role_row.rolcreaterole OR role_row.rolinherit OR role_row.rolreplication OR role_row.rolbypassrls THEN
    RAISE EXCEPTION 'Owner role flags are not restricted';
  END IF;
END
$test$;

SET LOCAL ROLE weight_loss_private_owner;
CREATE TABLE health.independent_probe (id integer);
CREATE SEQUENCE health.independent_sequence;
CREATE FUNCTION health.independent_function() RETURNS integer LANGUAGE SQL AS 'SELECT 1';
CREATE TYPE health.independent_type AS (id integer);
CREATE TABLE control.independent_probe (id integer);
CREATE SEQUENCE control.independent_sequence;
CREATE FUNCTION control.independent_function() RETURNS integer LANGUAGE SQL AS 'SELECT 1';
CREATE TYPE control.independent_type AS (id integer);
RESET ROLE;

DO $test$
DECLARE role_name text; schema_name text; operation text;
BEGIN
  FOREACH role_name IN ARRAY ARRAY['anon','authenticated'] LOOP
    FOREACH schema_name IN ARRAY ARRAY['health','control'] LOOP
      FOREACH operation IN ARRAY ARRAY['USAGE','CREATE'] LOOP
        IF has_schema_privilege(role_name, schema_name, operation) THEN
          RAISE EXCEPTION 'Unexpected schema privilege: % % %', role_name, schema_name, operation;
        END IF;
      END LOOP;
      FOREACH operation IN ARRAY ARRAY['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] LOOP
        IF has_table_privilege(role_name, format('%I.independent_probe', schema_name), operation) THEN
          RAISE EXCEPTION 'Unexpected table privilege: % % %', role_name, schema_name, operation;
        END IF;
      END LOOP;
      FOREACH operation IN ARRAY ARRAY['USAGE','SELECT','UPDATE'] LOOP
        IF has_sequence_privilege(role_name, format('%I.independent_sequence', schema_name), operation) THEN
          RAISE EXCEPTION 'Unexpected sequence privilege: % % %', role_name, schema_name, operation;
        END IF;
      END LOOP;
      IF has_function_privilege(role_name, format('%I.independent_function()', schema_name), 'EXECUTE') THEN
        RAISE EXCEPTION 'Unexpected function privilege: % %', role_name, schema_name;
      END IF;
      IF has_type_privilege(role_name, format('%I.independent_type', schema_name), 'USAGE') THEN
        RAISE EXCEPTION 'Unexpected type privilege: % %', role_name, schema_name;
      END IF;
    END LOOP;
  END LOOP;
  IF EXISTS (
      SELECT 1 FROM pg_namespace n,
        LATERAL aclexplode(COALESCE(n.nspacl, acldefault('n',n.nspowner))) a
      WHERE n.nspname IN ('health','control') AND a.grantee=0
  ) THEN RAISE EXCEPTION 'Unexpected PUBLIC schema grant'; END IF;
END
$test$;

SET LOCAL ROLE anon;
DO $test$
DECLARE schema_name text; query text;
BEGIN
  FOREACH schema_name IN ARRAY ARRAY['health','control'] LOOP
    FOREACH query IN ARRAY ARRAY[
      format('SELECT count(*) FROM %I.independent_probe',schema_name),
      format('INSERT INTO %I.independent_probe VALUES (1)',schema_name),
      format('SELECT nextval(%L)',schema_name||'.independent_sequence'),
      format('SELECT %I.independent_function()',schema_name),
      format('CREATE TABLE %I.unauthorized_probe (id integer)',schema_name)
    ] LOOP
      BEGIN
        EXECUTE query;
        RAISE EXCEPTION 'Unexpected anonymous access';
      EXCEPTION WHEN insufficient_privilege THEN NULL;
      END;
    END LOOP;
  END LOOP;
END
$test$;
RESET ROLE;

SET LOCAL ROLE authenticated;
DO $test$
DECLARE schema_name text; query text;
BEGIN
  FOREACH schema_name IN ARRAY ARRAY['health','control'] LOOP
    FOREACH query IN ARRAY ARRAY[
      format('SELECT count(*) FROM %I.independent_probe',schema_name),
      format('INSERT INTO %I.independent_probe VALUES (1)',schema_name),
      format('SELECT nextval(%L)',schema_name||'.independent_sequence'),
      format('SELECT %I.independent_function()',schema_name),
      format('CREATE TABLE %I.unauthorized_probe (id integer)',schema_name)
    ] LOOP
      BEGIN
        EXECUTE query;
        RAISE EXCEPTION 'Unexpected authenticated access';
      EXCEPTION WHEN insufficient_privilege THEN NULL;
      END;
    END LOOP;
  END LOOP;
END
$test$;
RESET ROLE;
