-- Run as schema owner after migrations. Set the role with psql -v app_role=...
-- Provision the role separately with a secret-backed login and no superuser,
-- creator, replication, or role-inheritance grants.
GRANT USAGE ON SCHEMA public TO :"app_role";
GRANT SELECT ON accounts, sources, assets, observations, jobs, workers, sessions,
    cases, case_members TO :"app_role";
GRANT INSERT, UPDATE ON assets TO :"app_role";
GRANT INSERT ON observations TO :"app_role";
GRANT UPDATE ON jobs, workers TO :"app_role";
GRANT INSERT, UPDATE, DELETE ON sessions, cases, case_members TO :"app_role";
GRANT INSERT ON audit_events TO :"app_role";
GRANT USAGE ON SEQUENCE audit_events_id_seq TO :"app_role";
