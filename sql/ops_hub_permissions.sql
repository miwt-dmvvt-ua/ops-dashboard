-- Виконайте у SQL Editor вашого головного проєкту Supabase (bwbbchtyrjuapmgffwnb),
-- щоб усунути HTTP 403 для ops_hub.v_ampu_incidents та відкрити схему ops_hub.
GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_canal_queues TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_ampu_incidents TO anon, authenticated, service_role;

-- Якщо v_ampu_incidents має security_invoker = true і впирається в RLS базової таблиці:
ALTER VIEW ops_hub.v_ampu_incidents SET (security_invoker = false);
ALTER VIEW ops_hub.v_canal_queues SET (security_invoker = false);
