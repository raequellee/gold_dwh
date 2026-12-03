-- RBAC / least privilege. Jalankan MANUAL sebagai superuser (postgres) di database gold_dwh.
-- Ganti GANTI_PASSWORD_* sebelum menjalankan. JANGAN commit password asli ke GitHub.
CREATE ROLE etl_user LOGIN PASSWORD 'GANTI_PASSWORD_ETL';
CREATE ROLE analis   LOGIN PASSWORD 'GANTI_PASSWORD_ANALIS';

GRANT USAGE ON SCHEMA staging, dw, audit TO etl_user;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA staging, dw TO etl_user;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA audit TO etl_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA dw, audit TO etl_user;

GRANT USAGE ON SCHEMA dw TO analis;               -- analis/Power BI: baca saja, hanya schema dw
GRANT SELECT ON ALL TABLES IN SCHEMA dw TO analis;
ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO analis;

GRANT USAGE ON SCHEMA audit TO analis;            -- dashboard boleh melihat riwayat ETL (audit trail)
GRANT SELECT ON audit.etl_log TO analis;          -- staging sengaja TIDAK diberikan (least privilege)
