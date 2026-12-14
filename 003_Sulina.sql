-- Коли в Ops-Reporting подається або коригується бюлетень АМПУ (вручну чи при автоімпорті Word/PDF),--
-- у полі «Причина / деталі» для «Канал Суліна» (або в тексті PDF/Word) достатньо вказати рядок у форматі:--
-- Прохід суден відкрито (очікують заходу: 8, виходу: 5, пройшло: 11) --
-- і тоді нічого в базу руками вносити не треба — щойно бюлетень збережено в Ops-Reporting, ops-dashboard сам автоматично витягне 8 / 5 / 13 і 11.--

DROP VIEW IF EXISTS ops_hub.v_canal_queues;

CREATE VIEW ops_hub.v_canal_queues AS
WITH latest_ampu AS (
  SELECT id, report_date, report_time, summary_notes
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
    la.report_time,
    la.summary_notes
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
  COALESCE(
    NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:пройш\w*|прохід)\D{0,15}(\d+)', 'i'))[1], '')::integer,
    q.passed_24h
  ) AS passed_24h,
  q.passed_ytd,
  COALESCE(
    NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вх[іід.]*|заход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer,
    q.queue_in
  ) AS queue_in,
  COALESCE(
    NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вих[іід.]*|виход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer,
    q.queue_out
  ) AS queue_out,
  CASE
    WHEN COALESCE(NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вх[іід.]*|заход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer, 0)
       + COALESCE(NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вих[іід.]*|виход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer, 0) > 0
    THEN COALESCE(NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вх[іід.]*|заход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer, 0)
       + COALESCE(NULLIF((regexp_match(COALESCE(mc.reason,'') || ' ' || COALESCE(mc.summary_notes,''), '(?:вих[іід.]*|виход[уі])\D{0,12}(\d+)', 'i'))[1], '')::integer, 0)
    ELSE q.queue_total
  END AS queue_total,
  q.max_draft,
  q.queue_note,
  mc.report_date,
  mc.report_time,
  mc.summary_notes
FROM ops_hub.channel_queues q
LEFT JOIN mapped_canals mc ON mc.mapped_id = q.channel_id;

GRANT SELECT ON ops_hub.v_canal_queues TO anon, authenticated, service_role;
NOTIFY pgrst, 'reload schema';
