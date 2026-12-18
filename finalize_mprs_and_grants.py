# finalize_mprs_and_grants.py
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DP_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"
DP_KEY = "sb_publishable_TW3_RvzDwi2GTaTwFNQz9Q_u3wAwLiw"


def get_text(url: str) -> str:
    try:
        with urlopen(Request(url, headers={"User-Agent": "miwt-ops-dashboard"}), timeout=20) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def main() -> None:
    root = Path(__file__).resolve().parent

    # 1. Перевіряємо ключ DataPort
    try:
        with urlopen(Request(f"{DP_URL}/rest/v1/v_cargo_analytics?select=*&limit=1", headers={"apikey": DP_KEY}), timeout=15) as r:
            print("DataPort ключ працює:", r.status)
    except HTTPError as e:
        print(f"DataPort anon-доступ: HTTP {e.code} (потрібен DATAPORT_SUPABASE_SERVICE_ROLE_KEY у Secrets або виконати sql/dataport_grants.sql)")

    # 2. Генеруємо sql/dataport_grants.sql
    dp_sql = root / "sql" / "dataport_grants.sql"
    dp_sql.write_text(
        """-- Виконайте у SQL Editor проєкту DataPort/VDM (ogopbpmxpxjzvzktxder),
-- якщо хочете, щоб статистика DataPort оновлювалась без service_role ключа:
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT SELECT ON public.v_cargo_analytics TO anon, authenticated;
GRANT SELECT ON public.v_port_vessels TO anon, authenticated;
GRANT SELECT ON public.fact_corridors_cargo TO anon, authenticated;
GRANT SELECT ON public.fact_corridors_vessels TO anon, authenticated;
GRANT SELECT ON public.fact_corridors_attacks TO anon, authenticated;
GRANT SELECT ON public.dataport_cache_meta TO anon, authenticated;
""",
        encoding="utf-8",
    )
    print(f"OK: створено {dp_sql}")

    # 3. Дивимось точні колонки ops_reporting.mprs_indicators у репозиторії Ops-Reporting
    mprs_cols: list[str] = []
    for fname in ("Ops-Reporting V2.sql", "schema.sql", "FIX_STALE_ICE_REPORTS.sql"):
        txt = get_text(f"https://raw.githubusercontent.com/miwt-dmvvt-ua/Ops-Reporting/main/{fname.replace(' ', '%20')}")
        m = re.search(r"CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+ops_reporting\.mprs_indicators\s*\(([\s\S]*?)\);", txt, re.I)
        if m:
            cols = re.findall(r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s+(?:bigint|int|integer|numeric|text|varchar|date|timestamp|boolean|uuid|jsonb)", m.group(1), re.I | re.M)
            if cols:
                mprs_cols = cols
                print(f"Колонки ops_reporting.mprs_indicators ({fname}): {cols}")
                break

    # 4. Додаємо в scripts/sync_script.py автоматичне підхоплення свіжого МПРС з ops_hub.v_mprs_indicators
    sync_p = root / "scripts" / "sync_script.py"
    src = sync_p.read_text(encoding="utf-8")
    if "_apply_ops_mprs_if_newer" not in src:
        helper = '''
def _apply_ops_mprs_if_newer(payload: dict[str, Any], mprs_rows: list[dict[str, Any]]) -> None:
    if not mprs_rows:
        return
    r = mprs_rows[0]
    def _pick(*keys: str, default: int = 0) -> int:
        for k in keys:
            if k in r and r[k] is not None:
                try:
                    return int(r[k])
                except Exception:
                    pass
        return default

    rdate_raw = str(r.get("report_date") or r.get("date") or r.get("created_at") or "")[:10]
    if not rdate_raw:
        return
    m_iso = re.match(r"^(\\d{4})-(\\d{2})-(\\d{2})", rdate_raw)
    ua_date = f"{m_iso.group(3)}.{m_iso.group(2)}.{m_iso.group(1)}" if m_iso else rdate_raw

    # Оновлюємо SAR-метрики, якщо у Ops-Reporting є дані за новішу дату
    sar = payload.get("sar") or {}
    d24 = _pick("distress_24h", "distress_signals_24h", "signals_24h", default=sar.get("distress24h", 0))
    dytd = _pick("distress_ytd", "distress_signals_ytd", "signals_ytd", default=sar.get("distressYtd", 0))
    o24 = _pick("ops_24h", "sar_ops_24h", "operations_24h", default=sar.get("ops24h", 0))
    oytd = _pick("ops_ytd", "sar_ops_ytd", "operations_ytd", default=sar.get("opsYtd", 0))
    r24 = _pick("rescued_24h", "rescued_people_24h", default=sar.get("rescued24h", 0))
    rytd = _pick("rescued_ytd", "rescued_people_ytd", default=sar.get("rescuedYtd", 0))
    e24 = _pick("escort_24h", "escorted_24h", default=sar.get("escort24h", 0))
    eytd = _pick("escort_ytd", "escorted_ytd", default=sar.get("escortYtd", 0))
    s24 = _pick("safety_24h", "safety_msgs_24h", default=sar.get("safety24h", 0))
    sytd = _pick("safety_ytd", "safety_msgs_ytd", default=sar.get("safetyYtd", 0))
    u_on = _pick("units_on_duty", "ready_units", default=sar.get("unitsOnDuty", 0))
    u_tot = max(1, _pick("units_total", "total_units", default=sar.get("unitsTotal", 1)))

    payload["sar"] = {
        "distress24h": d24, "distressYtd": dytd, "ops24h": o24, "opsYtd": oytd,
        "rescued24h": r24, "rescuedYtd": rytd, "escort24h": e24, "escortYtd": eytd,
        "safety24h": s24, "safetyYtd": sytd, "unitsOnDuty": u_on, "unitsTotal": u_tot,
    }
    payload["reference_date"] = ua_date
    ev_time = ua_date[:5] + " " + str(r.get("report_time") or "08:00")[:5]
    summary = str(r.get("summary") or r.get("notes") or f"Звіт КП «МПРС» з Ops-Reporting станом на {ua_date}")
    for key, val24, val_ytd in (
        ("distress", d24, dytd), ("operations", o24, oytd),
        ("rescued", r24, rytd), ("escort", e24, eytd), ("safety", s24, sytd),
    ):
        blk = (payload.get("sarKpiDetails") or {}).get(key)
        if blk is not None:
            ev = {"time": ev_time, "vessel": f"Звіт КП «МПРС» ({ua_date})", "channel": "Ops-Reporting / ДМРКЦ", "action": f"{summary} (доба: {val24}, з поч. року: {val_ytd})", "status": "Опрацьовано"}
            blk["events"] = [ev] + [x for x in (blk.get("events") or []) if x.get("time") != ev_time]
'''
        src = src.replace("def build_payload_from_supabase(", helper + "\ndef build_payload_from_supabase(", 1)
        src = src.replace(
            '    payload.update(ext_data)\n    return payload',
            '    payload.update(ext_data)\n    _apply_ops_mprs_if_newer(payload, ext_data.get("opsMprsIndicators") or [])\n    return payload',
            1,
        )
        sync_p.write_text(src, encoding="utf-8")
        print("OK: додано _apply_ops_mprs_if_newer у scripts/sync_script.py")


if __name__ == "__main__":
    main()