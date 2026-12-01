-- The migration creator must be able to create roles and SET ROLE to this owner.
-- Fail on existing names: never adopt or modify a pre-existing role or schema.
DO $foundation$
BEGIN
    CREATE ROLE weight_loss_private_owner
        NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
    -- PostgreSQL 16+ role creators do not automatically receive SET ROLE.
    EXECUTE format('GRANT weight_loss_private_owner TO %I WITH SET TRUE, INHERIT FALSE', current_user);

    CREATE SCHEMA health AUTHORIZATION weight_loss_private_owner;
    CREATE SCHEMA control AUTHORIZATION weight_loss_private_owner;
    SET LOCAL ROLE weight_loss_private_owner;
    REVOKE ALL ON SCHEMA health, control FROM PUBLIC, anon, authenticated;

    -- Defaults belong to the creating role, not the schema owner. Future private
    -- object migrations must SET ROLE to weight_loss_private_owner or explicitly
    -- establish and test equivalent defaults for their actual creator.
    ALTER DEFAULT PRIVILEGES FOR ROLE weight_loss_private_owner REVOKE ALL ON TABLES FROM PUBLIC, anon, authenticated;
    ALTER DEFAULT PRIVILEGES FOR ROLE weight_loss_private_owner REVOKE ALL ON SEQUENCES FROM PUBLIC, anon, authenticated;
    ALTER DEFAULT PRIVILEGES FOR ROLE weight_loss_private_owner REVOKE ALL ON FUNCTIONS FROM PUBLIC, anon, authenticated;
    ALTER DEFAULT PRIVILEGES FOR ROLE weight_loss_private_owner REVOKE ALL ON TYPES FROM PUBLIC, anon, authenticated;
    ALTER DEFAULT PRIVILEGES FOR ROLE weight_loss_private_owner REVOKE ALL ON SCHEMAS FROM PUBLIC, anon, authenticated;
    RESET ROLE;
END
$foundation$;
