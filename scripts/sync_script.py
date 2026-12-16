#!/usr/bin/env python3
"""
Синхронізація оперативних даних із Supabase та формування валідованого dashboard-data.json.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_JSON = ROOT_DIR / "dashboard-data.json"
FALLBACK_HTML = ROOT_DIR / "index.html"


def load_fallback_from_html() -> dict:
    if not FALLBACK_HTML.exists():
        return {}
    content = FALLBACK_HTML.read_text(encoding="utf-8")
    start_marker = '<script id="fallback-dashboard-data" type="application/json">'
    end_marker = "</script>"
    s_idx = content.find(start_marker)
    if s_idx == -1:
        return {}
    s_idx += len(start_marker)
    e_idx = content.find(end_marker, s_idx)
    if e_idx == -1:
        return {}
    try:
        return json.loads(content[s_idx:e_idx])
    except json.JSONDecodeError:
        return {}


def fetch_table(base_url: str, api_key: str, table: str, order_by: str | None = None) -> list[dict]:
    query = "select=*"
    if order_by:
        query += "&order=" + urllib.parse.quote(order_by, safe=".,")
    url = f"{base_url.rstrip('/')}/rest/v1/{table}?{query}"
    headers = {
        "apikey": api_key,
        "Accept": "application/json",
    }
    if api_key.count(".") == 2:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return payload if isinstance(payload, list) else []
    except urllib.error.HTTPError as exc:
        if order_by:
            return fetch_table(base_url, api_key, table, order_by=None)
        body = exc.read().decode("utf-8", errors="ignore")[:160]
        print(f"[WARN] {table}: HTTP {exc.code} {body}", file=sys.stderr)
        return []
    except Exception as exc:
        print(f"[WARN] {table}: {exc}", file=sys.stderr)
        return []


def validate_and_build_dataset(base_data: dict, tables: dict[str, list[dict]]) -> dict:
    dataset = dict(base_data)
    dataset["generated_at"] = datetime.now(timezone.utc).isoformat()
    dataset.setdefault("reference_date", date.today().isoformat())

    sar_rows = tables.get("sar_metrics", [])
    if sar_rows:
        m = sar_rows[0]
        if m.get("reference_date"):
            dataset["reference_date"] = str(m["reference_date"])
        if m.get("ministry"):
            dataset["ministry"] = str(m["ministry"])
        if m.get("department"):
            dataset["department"] = str(m["department"])
        dataset["sar"] = {
            "distress24h": int(m.get("distress_24h") or 0),
            "distressYtd": int(m.get("distress_ytd") or 0),
            "ops24h": int(m.get("ops_24h") or 0),
            "opsYtd": int(m.get("ops_ytd") or 0),
            "rescued24h": int(m.get("rescued_24h") or 0),
            "rescuedYtd": int(m.get("rescued_ytd") or 0),
            "escort24h": int(m.get("escort_24h") or 0),
            "escortYtd": int(m.get("escort_ytd") or 0),
            "safety24h": int(m.get("safety_24h") or 0),
            "safetyYtd": int(m.get("safety_ytd") or 0),
            "unitsOnDuty": int(m.get("units_on_duty") or 0),
            "unitsTotal": max(1, int(m.get("units_total") or 1)),
        }

    op_ports = tables.get("operating_ports", [])
    if op_ports:
        dataset["operatingPorts"] = [
            {
                "id": p.get("id", ""),
                "name": p.get("name", ""),
                "locode": p.get("locode", ""),
                "statusType": p.get("status_type", "unrestricted"),
                "statusLabel": p.get("status_label", "Без обмежень"),
                "format": p.get("format_work", "Цілодобово (24/7)"),
                "berthsActive": p.get("berths_active", "0 / 0"),
                "draftMax": p.get("draft_max", "—"),
                "note": p.get("note", ""),
            }
            for p in op_ports
        ]

    channels = tables.get("channels_status", [])
    if channels:
        dataset["channels"] = [
            {
                "id": c.get("id", ""),
                "name": c.get("name", ""),
                "shortDesc": c.get("short_desc", ""),
                "statusType": c.get("status_type", "open"),
                "statusLabel": c.get("status_label", "Відкрито"),
                "maxDraft": c.get("max_draft", "—"),
                "mode": c.get("mode", ""),
                "details": c.get("details", ""),
            }
            for c in channels
        ]

    seaports = tables.get("seaports", [])
    if seaports:
        dataset["allPortsRegistry"] = [
            {
                "name": pr.get("name", ""),
                "locode": pr.get("locode", ""),
                "basin": pr.get("basin", ""),
                "status": pr.get("status", "open"),
                "statusLabel": pr.get("status_label", "Відкритий"),
                "facilities": int(pr.get("facilities_count") or 0),
                "note": pr.get("note", ""),
            }
            for pr in seaports
        ]

    facilities = tables.get("port_facilities", [])
    if facilities:
        dataset["portFacilities"] = [
            {
                "id": f.get("id", ""),
                "name": f.get("name", ""),
                "port": f.get("port_name", ""),
                "status": f.get("status", "open"),
                "statusLabel": f.get("status_label", "Відкритий"),
                "secLevel": f.get("security_level", "MARSEC 1"),
                "actCode": f.get("act_code", ""),
                "actValid": bool(f.get("act_valid")),
                "planStatus": f.get("plan_status", "active"),
                "planLabel": f.get("plan_label", "Діючий"),
            }
            for f in facilities
        ]

    sar_units = tables.get("sar_units", [])
    if sar_units:
        dataset["sarUnits"] = [
            {
                "unit": u.get("unit_name", ""),
                "base": u.get("base_name", ""),
                "status": u.get("status", "На чергуванні"),
                "readiness": u.get("readiness", ""),
            }
            for u in sar_units
        ]

    kpi_events = tables.get("sar_kpi_events", [])
    if kpi_events:
        kpi_map: dict[str, dict] = {}
        for k, v in (dataset.get("sarKpiDetails") or {}).items():
            kpi_map[k] = {"title": v.get("title", k), "events": []}
        for ev in kpi_events:
            key = ev.get("kpi_key") or "general"
            if key not in kpi_map:
                kpi_map[key] = {"title": ev.get("kpi_title") or key, "events": []}
            elif ev.get("kpi_title"):
                kpi_map[key]["title"] = ev["kpi_title"]
            kpi_map[key]["events"].append({
                "time": ev.get("event_time", ""),
                "vessel": ev.get("vessel", ""),
                "channel": ev.get("channel", ""),
                "action": ev.get("action_text", ""),
                "status": ev.get("status_label", ""),
            })
        dataset["sarKpiDetails"] = kpi_map

    conv_vessels = [v for v in tables.get("convention_vessels", []) if v.get("is_active", True)]
    vb_rows = tables.get("vessel_breakdown", [])
    if conv_vessels:
        issc_cnt = sum(
            1 for r in conv_vessels
            if str(r.get("cert_expiry") or "").strip()
            and not any(bad in str(r.get("conclusion") or "").lower() for bad in ("недійсн", "анульов", "призупин", "відмов"))
        )
        dataset["vesselsSummary"] = {"total": len(conv_vessels), "isscIssued": issc_cnt}
    elif vb_rows:
        breakdown = [
            {
                "category": v.get("category", ""),
                "total": int(v.get("total_vessels") or 0),
                "issc": int(v.get("issc_issued") or 0),
                "flag": v.get("flag_state", "Україна"),
                "note": v.get("note", ""),
            }
            for v in vb_rows
        ]
        dataset["vesselBreakdown"] = breakdown
        total_v = sum(item["total"] for item in breakdown)
        issc_v = sum(item["issc"] for item in breakdown)
        if total_v > 0:
            dataset["vesselsSummary"] = {"total": total_v, "isscIssued": issc_v}

    return dataset


def main() -> int:
    base_data = load_fallback_from_html()
    if OUTPUT_JSON.exists():
        try:
            existing = json.loads(OUTPUT_JSON.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                merged = dict(base_data)
                merged.update(existing)
                base_data = merged
        except json.JSONDecodeError:
            pass

    supabase_url = os.environ.get("SUPABASE_URL", "").strip()
    api_key = (
        os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.environ.get("SUPABASE_ANON_KEY", "").strip()
    )

    table_specs = {
        "sar_metrics": "id.desc",
        "operating_ports": "sort_order.asc",
        "channels_status": "sort_order.asc",
        "seaports": "sort_order.asc",
        "port_facilities": "sort_order.asc",
        "sar_units": "sort_order.asc",
        "sar_kpi_events": "sort_order.asc",
        "vessel_breakdown": "sort_order.asc",
        "convention_vessels": "id.asc",
    }

    fetched: dict[str, list[dict]] = {}
    if supabase_url and api_key:
        for tbl, order_col in table_specs.items():
            fetched[tbl] = fetch_table(supabase_url, api_key, tbl, order_col)
    else:
        print("[INFO] SUPABASE_URL / ключ не задано — використано базовий/локальний датасет.")

    final_dataset = validate_and_build_dataset(base_data, fetched)
    OUTPUT_JSON.write_text(
        json.dumps(final_dataset, ensure_ascii=False, indent=2) + "
",
        encoding="utf-8",
    )
    print(f"[OK] Згенеровано {OUTPUT_JSON.name} (дата: {final_dataset.get('reference_date')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
