-- The login the MCP server uses. It can read three tables and nothing else. Safe to rerun.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcp_reader') THEN
        CREATE ROLE mcp_reader LOGIN;
    END IF;
    -- By default, any login can create temporary tables. Turn that off for this database.
    EXECUTE format('REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC', current_database());
END $$;

-- The real protection: SELECT is the only permission granted on the data.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
-- Any login can also create "large objects" (stored files) by default. Turn that off too.
REVOKE EXECUTE ON FUNCTION lo_create(oid), lo_creat(integer), lo_from_bytea(oid, bytea) FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO mcp_reader;
GRANT SELECT ON jobs, skills, job_skills TO mcp_reader;

-- Extra safety. A session can switch these off, so they back up the permissions, not replace them.
ALTER ROLE mcp_reader SET default_transaction_read_only = on;
ALTER ROLE mcp_reader SET statement_timeout = '5s';
