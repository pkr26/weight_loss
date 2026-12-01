-- All objects in this file are synthetic and are rolled back by the runner.
DO $check$
DECLARE schema_name text; role_name text;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'weight_loss_private_owner'
                   AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
                   AND NOT rolcreaterole AND NOT rolinherit AND NOT rolreplication AND NOT rolbypassrls) THEN
        RAISE EXCEPTION 'private owner attributes are incorrect';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_auth_members m JOIN pg_roles owner ON owner.oid = m.roleid
               JOIN pg_roles member ON member.oid = m.member
               WHERE owner.rolname = 'weight_loss_private_owner' AND member.rolname <> current_user) THEN
        RAISE EXCEPTION 'unexpected private owner membership';
    END IF;
    FOREACH schema_name IN ARRAY ARRAY['health', 'control'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_namespace n JOIN pg_roles r ON r.oid = n.nspowner
                       WHERE n.nspname = schema_name AND r.rolname = 'weight_loss_private_owner') THEN
            RAISE EXCEPTION 'private schema ownership is incorrect';
        END IF;
        IF EXISTS (SELECT 1 FROM pg_namespace n,
                   LATERAL aclexplode(COALESCE(n.nspacl, acldefault('n', n.nspowner))) a
                   WHERE n.nspname = schema_name AND a.grantee = 0) THEN
            RAISE EXCEPTION 'PUBLIC has private schema privileges';
        END IF;
        FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated'] LOOP
            IF has_schema_privilege(role_name, schema_name, 'USAGE') OR
               has_schema_privilege(role_name, schema_name, 'CREATE') OR
               pg_has_role(role_name, 'weight_loss_private_owner', 'MEMBER') THEN
                RAISE EXCEPTION 'application role has private schema or owner privileges';
            END IF;
        END LOOP;
    END LOOP;
END
$check$;

SET LOCAL ROLE weight_loss_private_owner;
CREATE TABLE health.synthetic_table (id integer PRIMARY KEY);
CREATE SEQUENCE control.synthetic_sequence;
CREATE FUNCTION health.synthetic_function() RETURNS integer LANGUAGE sql AS 'SELECT 1';
CREATE TYPE control.synthetic_type AS ENUM ('synthetic');
RESET ROLE;

DO $check$
DECLARE role_name text; action text;
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_roles r ON r.oid = c.relowner
        WHERE n.nspname IN ('health','control') AND r.rolname <> 'weight_loss_private_owner'
    ) OR NOT EXISTS (
        SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        JOIN pg_roles r ON r.oid = p.proowner
        WHERE n.nspname = 'health' AND p.proname = 'synthetic_function' AND r.rolname = 'weight_loss_private_owner'
    ) OR NOT EXISTS (
        SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
        JOIN pg_roles r ON r.oid = t.typowner
        WHERE n.nspname = 'control' AND t.typname = 'synthetic_type' AND r.rolname = 'weight_loss_private_owner'
    ) THEN RAISE EXCEPTION 'synthetic object ownership is incorrect'; END IF;
    FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        FOREACH action IN ARRAY ARRAY['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] LOOP
            IF has_table_privilege(role_name, 'health.synthetic_table', action) THEN
                RAISE EXCEPTION 'unexpected table default privilege';
            END IF;
        END LOOP;
        FOREACH action IN ARRAY ARRAY['USAGE','SELECT','UPDATE'] LOOP
            IF has_sequence_privilege(role_name, 'control.synthetic_sequence', action) THEN
                RAISE EXCEPTION 'unexpected sequence default privilege';
            END IF;
        END LOOP;
        IF has_function_privilege(role_name, 'health.synthetic_function()', 'EXECUTE') OR
           has_type_privilege(role_name, 'control.synthetic_type', 'USAGE') THEN
            RAISE EXCEPTION 'unexpected function or type default privilege';
        END IF;
    END LOOP;
END
$check$;

-- The application roles execute actual denied SQL, rather than ACL inspection only.
SET LOCAL ROLE anon;
DO $denial$
DECLARE command text;
BEGIN
    FOREACH command IN ARRAY ARRAY[
      'SELECT * FROM health.synthetic_table',
      'INSERT INTO health.synthetic_table VALUES (1)',
      'CREATE TABLE control.forbidden (id integer)',
      'SELECT health.synthetic_function()',
      'SELECT nextval(''control.synthetic_sequence'')',
      'SELECT ''synthetic''::control.synthetic_type'
    ] LOOP
        BEGIN
            EXECUTE command;
            RAISE EXCEPTION 'access unexpectedly succeeded';
        EXCEPTION WHEN insufficient_privilege THEN NULL;
        END;
    END LOOP;
END
$denial$;
RESET ROLE;

SET LOCAL ROLE authenticated;
DO $denial$
DECLARE command text;
BEGIN
    FOREACH command IN ARRAY ARRAY[
      'SELECT * FROM health.synthetic_table',
      'INSERT INTO health.synthetic_table VALUES (1)',
      'CREATE TABLE control.forbidden (id integer)',
      'SELECT health.synthetic_function()',
      'SELECT nextval(''control.synthetic_sequence'')',
      'SELECT ''synthetic''::control.synthetic_type'
    ] LOOP
        BEGIN
            EXECUTE command;
            RAISE EXCEPTION 'access unexpectedly succeeded';
        EXCEPTION WHEN insufficient_privilege THEN NULL;
        END;
    END LOOP;
END
$denial$;
RESET ROLE;
