-- =============================================================================
-- Перевірка інтеграції Ops-Reporting -> ops-dashboard (Supabase SQL Editor)
-- Виконуйте блоками. Якщо якийсь запит падає — див. коментарі нижче.
-- =============================================================================

-- 1) Чи існують в'юхи ops_hub (мають бути v_canal_queues і v_ampu_incidents)
select table_schema, table_name
from information_schema.views
where table_schema = 'ops_hub'
order by table_name;

-- 2) Чи є дані в'юх
select count(*) as ampu_incidents_rows from ops_hub.v_ampu_incidents;
select count(*) as canal_queues_rows   from ops_hub.v_canal_queues;

-- 3) Останні бюлетені в Ops-Reporting (джерело для в'юх)
select id, report_type, report_date, report_time, status, title
from ops_reporting.operational_reports
order by report_date desc, report_time desc
limit 5;

-- 4) Якщо п.1 порожній або п.2 дає помилку "relation does not exist":
--    в'юхи створюються лише тоді, коли схема ops_reporting ВЖЕ існує.
--    Спершу виконайте Ops-Reporting SQL, потім повторно 002_ops_hub_readonly.sql і 003_Sulina.sql.

-- 5) Якщо п.2 дає помилку "permission denied" або API повертає 406 (PGRST106):
--    Supabase -> Settings -> API -> Exposed schemas -> додати ops_hub -> Save.
--    Також переконайтеся, що виконано GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated, service_role.
