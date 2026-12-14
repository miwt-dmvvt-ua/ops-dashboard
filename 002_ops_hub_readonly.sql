-- ============================================================================
-- 002_ops_hub_readonly.sql
-- Ізольована схема ops_hub для ops-dashboard (без змін у public та ops_reporting)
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

-- 2. Представлення з Ops-Reporting (тільки якщо схема ops_reporting існує)
DO $do$
BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = 'ops_reporting') THEN
    EXECUTE $v1$
      CREATE OR REPLACE VIEW ops_hub.v_canal_queues AS
      WITH latest_ampu AS (
        SELECT id, report_date, report_time
        FROM ops_reporting.operational_reports
        WHERE report_type = 'ampu_bulletin'
        ORDER BY report_date DESC, report_time DESC, id DESC
        LIMIT 1
      )
      SELECT
        COALESCE(q.channel_id,
          CASE
            WHEN cs.canal_name ILIKE '%сулін%' THEN 'sulina'
            WHEN cs.canal_name ILIKE '%бистре%' THEN 'bystre'
            WHEN cs.canal_name ILIKE '%коридор%' THEN 'ua-corridor'
            WHEN cs.canal_name ILIKE '%бузько%' THEN 'bdlk'
            WHEN cs.canal_name ILIKE '%херсон%' THEN 'kherson-ch'
            ELSE lower(regexp_replace(cs.canal_name, '[^a-zA-Z0-9]+', '-', 'g'))
          END
        ) AS channel_id,
        COALESCE(cs.canal_name, q.channel_name) AS channel_name,
        cs.is_open,
        cs.status_text,
        cs.reason,
        COALESCE(q.passed_24h, 0)  AS passed_24h,
        COALESCE(q.passed_ytd, 0)  AS passed_ytd,
        COALESCE(q.queue_in, 0)    AS queue_in,
        COALESCE(q.queue_out, 0)   AS queue_out,
        COALESCE(q.queue_total, 0) AS queue_total,
        q.max_draft,
        q.queue_note,
        la.report_date,
        la.report_time
      FROM ops_hub.channel_queues q
      FULL OUTER JOIN (
        SELECT cs.*
        FROM ops_reporting.canal_statuses cs
        JOIN latest_ampu la ON la.id = cs.report_id
      ) cs
        ON (
          (q.channel_id = 'sulina'      AND cs.canal_name ILIKE '%сулін%') OR
          (q.channel_id = 'bystre'      AND cs.canal_name ILIKE '%бистре%') OR
          (q.channel_id = 'ua-corridor' AND cs.canal_name ILIKE '%коридор%') OR
          (q.channel_id = 'bdlk'        AND cs.canal_name ILIKE '%бузько%') OR
          (q.channel_id = 'kherson-ch'  AND cs.canal_name ILIKE '%херсон%')
        )
      LEFT JOIN latest_ampu la ON true;
    $v1$;

    EXECUTE $v2$
      CREATE OR REPLACE VIEW ops_hub.v_ampu_incidents AS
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

-- 3. Агреговані RPC для DataPort (створюються лише якщо таблиці DataPort у цій БД)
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

    REVOKE ALL ON FUNCTION ops_hub.get_port_cargo_summary() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION ops_hub.get_port_cargo_summary() TO anon, authenticated;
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

    REVOKE ALL ON FUNCTION ops_hub.get_vessel_calls_summary() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION ops_hub.get_vessel_calls_summary() TO anon, authenticated;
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
          SELECT
            v.port_name,
            SUM(COALESCE(v.vessels_count, 0))::INTEGER AS vessels_count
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

    REVOKE ALL ON FUNCTION ops_hub.get_corridor_and_attacks_summary() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION ops_hub.get_corridor_and_attacks_summary() TO anon, authenticated;
  END IF;
END $do$;

-- 4. Права доступу на ops_hub
GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated;
GRANT SELECT ON ALL TABLES IN SCHEMA ops_hub TO anon, authenticated;

ALTER TABLE ops_hub.channel_queues ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ops_hub_read_queues ON ops_hub.channel_queues;
CREATE POLICY ops_hub_read_queues ON ops_hub.channel_queues
  FOR SELECT TO anon, authenticated USING (true);
