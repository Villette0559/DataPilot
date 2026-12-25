-- Local synthetic database only; execute AFTER migration as demo owner.
\set ON_ERROR_STOP on
BEGIN;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'datapilot_reader') THEN
        CREATE ROLE datapilot_reader LOGIN PASSWORD 'local_reader';
    END IF;
END $$;
ALTER ROLE datapilot_reader NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
ALTER ROLE datapilot_reader IN DATABASE datapilot_sales SET default_transaction_read_only = on;
ALTER ROLE datapilot_reader IN DATABASE datapilot_sales SET statement_timeout = '5s';
REVOKE CREATE, TEMPORARY ON DATABASE datapilot_sales FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE datapilot_sales TO datapilot_reader;
GRANT USAGE ON SCHEMA public TO datapilot_reader;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM datapilot_reader;
GRANT SELECT ON regions, customers, products, orders, order_items TO datapilot_reader;
COMMIT;
