-- ============================================================================
-- 002_ops_hub_readonly.sql (v2)
-- Ізольована схема ops_hub без змін у public / ops_reporting / DataPort
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS ops_hub;

-- 1. Таблиця черг та проходів по каналах (Суліна + черги, Бистре, Коридор)
CREATE TABLE IF NOT EXISTS ops_hub.channel_queues (
  channel_id       TEXT PRIMARY KEY,
  channel_name     TEXT NOT NULL,
  passed_24h       INTEGER NOT NULL DEFAULT 0,
  passed_ytd       INTEGER NOT NULL DEFAULT 0,
  queue_in         INTEGER NOT NULL DEFAULT 0,
  queue_out        INTEGER NOT NULL DEFAULT 0,
  queue_total      INTEGER GENERATED ALWAYS AS (queue_in + queue_out) STORED,
  max_draft        TEXT,
  queue_note       TEXT,
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO ops_hub.channel_queues (channel_id, channel_name, max_draft, queue_note)
VALUES
  ('sulina',      'Канал Суліна',                               '7.32 м', 'Очікування оперативних даних по черзі'),
  ('bystre',      'МПК гирло «Бистре»',                         '6.50 м', 'Прохід суден до портів Дунаю'),
  ('ua-corridor', 'Український морський коридор (Велика Одеса)', '15.0 м', 'Одеса · Чорноморськ · Південний'),
  ('bdlk',        'Бузько-Дніпровсько-Лиманський канал',        '—',      'Обмеження навігації воєнного стану'),
  ('kherson-ch',  'Херсонський морський канал',                 '—',      'Обмеження навігації воєнного стану')
ON CONFLICT (channel_id) DO NOTHING;

-- 2. Кеш-таблиця для DataPort (якщо DataPort в окремому Supabase-проєкті)
CREATE TABLE IF NOT EXISTS ops_hub.dataport_snapshot (
  id               INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
  cargo_stats      JSONB NOT NULL DEFAULT '[]'::jsonb,
  vessel_calls     JSONB NOT NULL DEFAULT '[]'::jsonb,
  corridor_by_port JSONB NOT NULL DEFAULT '[]'::jsonb,
  attacks_latest   JSONB,
  attacks_recent   JSONB NOT NULL DEFAULT '[]'::jsonb,
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO ops_hub.dataport_snapshot (id) VALUES (1) ON CONFLICT (id) DO NOTHING;

-- 3. Представлення з Ops-Reporting (без FULL OUTER JOIN, стабільне для PostgREST)
DO $do$
BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = 'ops_reporting') THEN
    DROP VIEW IF EXISTS ops_hub.v_canal_queues;
    EXECUTE $v1$
      CREATE VIEW ops_hub.v_canal_queues AS
      WITH latest_ampu AS (
        SELECT id, report_date, report_time
        FROM ops_reporting.operational_reports
        WHERE report_type = 'ampu_bulletin'
        ORDER BY report_date DESC, report_time DESC, id DESC
        LIMIT 1
      ),
      mapped_canals AS (
        SELECT DISTINCT ON (mapped_id)
          CASE
            WHEN cs.canal_name ILIKE '%сулін%'   THEN 'sulina'
            WHEN cs.canal_name ILIKE '%бистре%'  THEN 'bystre'
            WHEN cs.canal_name ILIKE '%коридор%' THEN 'ua-corridor'
            WHEN cs.canal_name ILIKE '%бузько%'  THEN 'bdlk'
            WHEN cs.canal_name ILIKE '%херсон%'  THEN 'kherson-ch'
            ELSE 'other-' || cs.ctid::text
          END AS mapped_id,
          cs.canal_name,
          cs.is_open,
          cs.status_text,
          cs.reason,
          la.report_date,
          la.report_time
        FROM ops_reporting.canal_statuses cs
        JOIN latest_ampu la ON la.id = cs.report_id
        ORDER BY mapped_id, cs.ctid DESC
      )
      SELECT
        q.channel_id,
        COALESCE(mc.canal_name, q.channel_name) AS channel_name,
        mc.is_open,
        mc.status_text,
        mc.reason,
        q.passed_24h,
        q.passed_ytd,
        q.queue_in,
        q.queue_out,
        q.queue_total,
        q.max_draft,
        q.queue_note,
        mc.report_date,
        mc.report_time
      FROM ops_hub.channel_queues q
      LEFT JOIN mapped_canals mc ON mc.mapped_id = q.channel_id;
    $v1$;

    DROP VIEW IF EXISTS ops_hub.v_ampu_incidents;
    EXECUTE $v2$
      CREATE VIEW ops_hub.v_ampu_incidents AS
      SELECT
        si.id,
        r.report_date,
        r.report_time,
        si.port_or_area,
        si.incident_time,
        si.category,
        si.severity,
        si.description,
        si.resolution,
        COALESCE(si.casualties, 0) AS casualties
      FROM ops_reporting.security_incidents si
      JOIN ops_reporting.operational_reports r ON r.id = si.report_id
      WHERE r.report_type = 'ampu_bulletin'
      ORDER BY r.report_date DESC, si.id DESC
      LIMIT 100;
    $v2$;
  END IF;
END $do$;

-- 4. RPC для DataPort: читають з таблиць DataPort, якщо вони в цій БД,
--    або з ops_hub.dataport_snapshot (щоб ніколи не було 404).
DO $do$
BEGIN
  IF to_regclass('public.v_cargo_analytics') IS NOT NULL THEN
    EXECUTE $fn1$
      CREATE OR REPLACE FUNCTION ops_hub.get_port_cargo_summary()
      RETURNS TABLE (
        port_name      TEXT,
        cluster_name   TEXT,
        period         TEXT,
        total_kt       NUMERIC,
        export_kt      NUMERIC,
        import_kt      NUMERIC,
        transit_kt     NUMERIC,
        cabotage_kt    NUMERIC,
        grain_kt       NUMERIC,
        prev_year_kt   NUMERIC
      )
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = public, ops_hub
      AS $body$
        SELECT
          v.port_name::TEXT,
          COALESCE(NULLIF(v.cluster, ''),
            CASE
              WHEN v.port_name ~* '(Одес|Чорномор|Південн)' THEN 'Велика Одеса'
              WHEN v.port_name ~* '(Ізмаїл|Рені|Усть-Дунайськ)' THEN 'Дунайський кластер'
              ELSE 'Інші порти'
            END
          )::TEXT AS cluster_name,
          v.period_str::TEXT AS period,
          ROUND(SUM(COALESCE(v.volume, 0))::numeric, 2) AS total_kt,
          ROUND(SUM(CASE WHEN v.direction ILIKE '%експорт%' THEN COALESCE(v.volume, 0) ELSE 0 END)::numeric, 2) AS export_kt,
          ROUND(SUM(CASE WHEN v.direction ILIKE '%імпорт%'  THEN COALESCE(v.volume, 0) ELSE 0 END)::numeric, 2) AS import_kt,
          ROUND(SUM(CASE WHEN v.direction ILIKE '%транзит%' THEN COALESCE(v.volume, 0) ELSE 0 END)::numeric, 2) AS transit_kt,
          ROUND(SUM(CASE WHEN v.direction ILIKE '%внутр%'   THEN COALESCE(v.volume, 0) ELSE 0 END)::numeric, 2) AS cabotage_kt,
          ROUND(SUM(CASE WHEN COALESCE(v.group_level_1,'') || ' ' || COALESCE(v.group_level_2,'') ~* 'зерн|хліб'
                         THEN COALESCE(v.volume, 0) ELSE 0 END)::numeric, 2) AS grain_kt,
          ROUND(SUM(COALESCE(v.volume_prev_year, 0))::numeric, 2) AS prev_year_kt
        FROM public.v_cargo_analytics v
        WHERE COALESCE(v.unit, 'тис. тонн') NOT ILIKE '%TEU%'
        GROUP BY v.port_name, cluster_name, v.period_str
        ORDER BY v.period_str DESC, total_kt DESC;
      $body$;
    $fn1$;
  ELSE
    EXECUTE $fn1_snap$
      CREATE OR REPLACE FUNCTION ops_hub.get_port_cargo_summary()
      RETURNS TABLE (
        port_name      TEXT,
        cluster_name   TEXT,
        period         TEXT,
        total_kt       NUMERIC,
        export_kt      NUMERIC,
        import_kt      NUMERIC,
        transit_kt     NUMERIC,
        cabotage_kt    NUMERIC,
        grain_kt       NUMERIC,
        prev_year_kt   NUMERIC
      )
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = ops_hub
      AS $body$
        SELECT
          x.port_name, x.cluster_name, x.period,
          x.total_kt, x.export_kt, x.import_kt, x.transit_kt, x.cabotage_kt, x.grain_kt, x.prev_year_kt
        FROM ops_hub.dataport_snapshot s,
        jsonb_to_recordset(s.cargo_stats) AS x(
          port_name TEXT, cluster_name TEXT, period TEXT,
          total_kt NUMERIC, export_kt NUMERIC, import_kt NUMERIC,
          transit_kt NUMERIC, cabotage_kt NUMERIC, grain_kt NUMERIC, prev_year_kt NUMERIC
        )
        WHERE s.id = 1;
      $body$;
    $fn1_snap$;
  END IF;

  IF to_regclass('public.v_port_vessels') IS NOT NULL THEN
    EXECUTE $fn2$
      CREATE OR REPLACE FUNCTION ops_hub.get_vessel_calls_summary()
      RETURNS TABLE (
        port_name      TEXT,
        cluster_name   TEXT,
        period         TEXT,
        vessels_count  INTEGER
      )
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = public, ops_hub
      AS $body$
        SELECT
          v.port_name::TEXT,
          COALESCE(NULLIF(v.cluster, ''),
            CASE
              WHEN v.port_name ~* '(Одес|Чорномор|Південн)' THEN 'Велика Одеса'
              WHEN v.port_name ~* '(Ізмаїл|Рені|Усть-Дунайськ)' THEN 'Дунайський кластер'
              ELSE 'Інші порти'
            END
          )::TEXT AS cluster_name,
          v.period_str::TEXT AS period,
          SUM(COALESCE(v.vessels_count, 0))::INTEGER AS vessels_count
        FROM public.v_port_vessels v
        GROUP BY v.port_name, cluster_name, v.period_str
        ORDER BY v.period_str DESC, vessels_count DESC;
      $body$;
    $fn2$;
  ELSE
    EXECUTE $fn2_snap$
      CREATE OR REPLACE FUNCTION ops_hub.get_vessel_calls_summary()
      RETURNS TABLE (
        port_name      TEXT,
        cluster_name   TEXT,
        period         TEXT,
        vessels_count  INTEGER
      )
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = ops_hub
      AS $body$
        SELECT x.port_name, x.cluster_name, x.period, x.vessels_count
        FROM ops_hub.dataport_snapshot s,
        jsonb_to_recordset(s.vessel_calls) AS x(
          port_name TEXT, cluster_name TEXT, period TEXT, vessels_count INTEGER
        )
        WHERE s.id = 1;
      $body$;
    $fn2_snap$;
  END IF;

  IF to_regclass('public.fact_corridors_cargo') IS NOT NULL
     AND to_regclass('public.fact_corridors_vessels') IS NOT NULL
     AND to_regclass('public.fact_corridors_attacks') IS NOT NULL THEN
    EXECUTE $fn3$
      CREATE OR REPLACE FUNCTION ops_hub.get_corridor_and_attacks_summary()
      RETURNS JSONB
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = public, ops_hub
      AS $body$
        WITH cargo_by_port AS (
          SELECT
            c.port_name,
            ROUND(COALESCE(
              NULLIF(SUM(CASE WHEN c.metric_type ~* '(всього|total|загалом)' THEN COALESCE(c.volume, 0) ELSE 0 END), 0),
              SUM(COALESCE(c.volume, 0))
            )::numeric, 2) AS total_kt,
            ROUND(SUM(CASE WHEN c.metric_type ~* '(зерн|grain)' THEN COALESCE(c.volume, 0) ELSE 0 END)::numeric, 2) AS grain_kt
          FROM public.fact_corridors_cargo c
          GROUP BY c.port_name
        ),
        vessels_by_port AS (
          SELECT v.port_name, SUM(COALESCE(v.vessels_count, 0))::INTEGER AS vessels_count
          FROM public.fact_corridors_vessels v
          GROUP BY v.port_name
        )
        SELECT jsonb_build_object(
          'corridor_by_port', COALESCE((
            SELECT jsonb_agg(row_to_json(t))
            FROM (
              SELECT
                COALESCE(c.port_name, v.port_name) AS port_name,
                COALESCE(c.total_kt, 0)            AS total_kt,
                COALESCE(c.grain_kt, 0)            AS grain_kt,
                COALESCE(v.vessels_count, 0)       AS vessels_count
              FROM cargo_by_port c
              FULL OUTER JOIN vessels_by_port v ON v.port_name = c.port_name
              ORDER BY total_kt DESC
            ) t
          ), '[]'::jsonb),
          'attacks_latest', (
            SELECT row_to_json(a)
            FROM (
              SELECT attack_date, period_str, objects_damaged, vessels_damaged, casualties, delta_objects, delta_vessels, delta_casualties
              FROM public.fact_corridors_attacks
              ORDER BY attack_date DESC
              LIMIT 1
            ) a
          ),
          'attacks_recent', COALESCE((
            SELECT jsonb_agg(row_to_json(a))
            FROM (
              SELECT attack_date, period_str, objects_damaged, vessels_damaged, casualties, delta_objects, delta_vessels, delta_casualties
              FROM public.fact_corridors_attacks
              ORDER BY attack_date DESC
              LIMIT 30
            ) a
          ), '[]'::jsonb)
        );
      $body$;
    $fn3$;
  ELSE
    EXECUTE $fn3_snap$
      CREATE OR REPLACE FUNCTION ops_hub.get_corridor_and_attacks_summary()
      RETURNS JSONB
      LANGUAGE sql
      SECURITY DEFINER
      SET search_path = ops_hub
      AS $body$
        SELECT jsonb_build_object(
          'corridor_by_port', s.corridor_by_port,
          'attacks_latest',   s.attacks_latest,
          'attacks_recent',   s.attacks_recent
        )
        FROM ops_hub.dataport_snapshot s
        WHERE s.id = 1;
      $body$;
    $fn3_snap$;
  END IF;
END $do$;

-- 5. Права доступу
GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated;
GRANT SELECT ON ALL TABLES IN SCHEMA ops_hub TO anon, authenticated;
REVOKE ALL ON FUNCTION ops_hub.get_port_cargo_summary() FROM PUBLIC;
REVOKE ALL ON FUNCTION ops_hub.get_vessel_calls_summary() FROM PUBLIC;
REVOKE ALL ON FUNCTION ops_hub.get_corridor_and_attacks_summary() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION ops_hub.get_port_cargo_summary() TO anon, authenticated;
GRANT EXECUTE ON FUNCTION ops_hub.get_vessel_calls_summary() TO anon, authenticated;
GRANT EXECUTE ON FUNCTION ops_hub.get_corridor_and_attacks_summary() TO anon, authenticated;

ALTER TABLE ops_hub.channel_queues ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ops_hub_read_queues ON ops_hub.channel_queues;
CREATE POLICY ops_hub_read_queues ON ops_hub.channel_queues
  FOR SELECT TO anon, authenticated USING (true);

ALTER TABLE ops_hub.dataport_snapshot ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ops_hub_read_snapshot ON ops_hub.dataport_snapshot;
CREATE POLICY ops_hub_read_snapshot ON ops_hub.dataport_snapshot
  FOR SELECT TO anon, authenticated USING (true);

-- Оновлюємо кеш схеми PostgREST
NOTIFY pgrst, 'reload schema';

GRANT USAGE ON SCHEMA ops_hub TO service_role;
GRANT ALL ON ALL TABLES IN SCHEMA ops_hub TO service_role;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO service_role;

DROP VIEW IF EXISTS ops_hub.v_ampu_incidents;
CREATE VIEW ops_hub.v_ampu_incidents AS
SELECT
  si.id,
  r.report_date,
  r.report_time,
  si.port_or_area,
  si.incident_time,
  si.category,
  si.severity,
  si.description,
  si.resolution,
  COALESCE(si.casualties, 0) AS casualties
FROM ops_reporting.security_incidents si
JOIN ops_reporting.operational_reports r ON r.id = si.report_id
WHERE r.report_type = 'ampu_bulletin'
ORDER BY r.report_date DESC, si.id DESC;

GRANT SELECT ON ops_hub.v_ampu_incidents TO anon, authenticated;
NOTIFY pgrst, 'reload schema';

UPDATE ops_hub.channel_queues
   SET queue_in = 8, queue_out = 5, passed_24h = 11,
       queue_note = 'Очікують заходу: 8, виходу: 5', updated_at = now()
 WHERE channel_id = 'sulina';
