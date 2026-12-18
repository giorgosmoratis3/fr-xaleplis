-- Read-only regression assertions. Each returns 1; a failed rule raises division by zero.
SELECT 1 / CASE WHEN count(*) = 1 AND bool_and(roles = ARRAY['authenticated']::name[] AND qual LIKE '%has_role%' AND qual LIKE '%admin%' AND qual NOT LIKE '% OR %') THEN 1 ELSE 0 END AS contact_admin_only
FROM pg_policies WHERE schemaname = 'public' AND tablename = 'contact_messages' AND cmd = 'SELECT';
SELECT 1 / CASE WHEN count(*) = 1 AND bool_and(roles = ARRAY['authenticated']::name[] AND qual LIKE '%has_role%' AND qual LIKE '%admin%' AND qual LIKE '%site-media%' AND qual NOT LIKE '% OR %') THEN 1 ELSE 0 END AS storage_admin_only
FROM pg_policies WHERE schemaname = 'storage' AND tablename = 'objects' AND cmd = 'SELECT';
