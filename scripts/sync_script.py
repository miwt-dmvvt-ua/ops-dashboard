# scripts/sync_script.py
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

try:
    from zoneinfo import ZoneInfo

    KYIV_TZ = ZoneInfo("Europe/Kyiv")
except Exception:
    KYIV_TZ = timezone.utc

DEFAULT_MAIN_SUPABASE_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
DEFAULT_MAIN_ANON_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
DEFAULT_DATAPORT_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"
DEFAULT_DATAPORT_KEY = "sb_publishable_TW3_RvzDwi2GTaTwFNQz9Q_u3wAwLiw"
DEFAULT_VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"
DEFAULT_VDM_KEY = "sb_publishable_TW3_RvzDwi2GTaTwFNQz9Q_u3wAwLiw"
DEFAULT_VDM_TABLE = "vessel_incidents"
DEFAULT_VDM_JSON_URL = ""
PAGE_SIZE = 1000
OCCUPIED_OR_CLOSED_CORRIDOR_PORTS = {
    "бердянськ",
    "маріуполь",
    "миколаїв",
    "ольвія",
    "херсон",
    "скадовськ",
    "білгород-дністровський",
    "білгород-дн.",
}
KNOWN_NON_VDM_TABLES = {
    "sar_metrics", "operating_ports", "channels_status", "seaports",
    "port_facilities", "sar_units", "sar_kpi_events", "vessel_breakdown",
    "convention_vessels", "v_canal_queues", "v_ampu_incidents", "dataport_snapshot",
}


def _current_kyiv_date() -> str:
    return datetime.now(KYIV_TZ).strftime("%d.%m.%Y")


def _current_kyiv_timestamp() -> str:
    return datetime.now(KYIV_TZ).strftime("%d.%m.%Y %H:%M:%S")


def _current_iso_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve_root_dir() -> Path:
    here = Path(__file__).resolve().parent
    if (here / "index.html").exists() or (here / "dashboard-data.json").exists():
        return here
    return here.parent


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


# ---------- Pure-Python MessagePack ----------
def _pack_msgpack_into(obj: Any, buf: bytearray) -> None:
    if obj is None:
        buf.append(0xC0)
    elif isinstance(obj, bool):
        buf.append(0xC3 if obj else 0xC2)
    elif isinstance(obj, int):
        if 0 <= obj <= 0x7F:
            buf.append(obj)
        elif -32 <= obj < 0:
            buf.extend(struct.pack("b", obj))
        elif 0 <= obj < 2**8:
            buf.extend((0xCC, obj))
        elif 0 <= obj < 2**16:
            buf.append(0xCD); buf.extend(struct.pack(">H", obj))
        elif 0 <= obj < 2**32:
            buf.append(0xCE); buf.extend(struct.pack(">I", obj))
        elif 0 <= obj < 2**64:
            buf.append(0xCF); buf.extend(struct.pack(">Q", obj))
        elif -128 <= obj < 0:
            buf.append(0xD0); buf.extend(struct.pack("b", obj))
        elif -32768 <= obj < 0:
            buf.append(0xD1); buf.extend(struct.pack(">h", obj))
        elif -2147483648 <= obj < 0:
            buf.append(0xD2); buf.extend(struct.pack(">i", obj))
        else:
            buf.append(0xD3); buf.extend(struct.pack(">q", obj))
    elif isinstance(obj, float):
        buf.append(0xCB); buf.extend(struct.pack(">d", obj))
    elif isinstance(obj, str):
        b = obj.encode("utf-8"); n = len(b)
        if n <= 31:
            buf.append(0xA0 | n)
        elif n < 256:
            buf.extend((0xD9, n))
        elif n < 65536:
            buf.append(0xDA); buf.extend(struct.pack(">H", n))
        else:
            buf.append(0xDB); buf.extend(struct.pack(">I", n))
        buf.extend(b)
    elif isinstance(obj, (list, tuple)):
        n = len(obj)
        if n <= 15:
            buf.append(0x90 | n)
        elif n < 65536:
            buf.append(0xDC); buf.extend(struct.pack(">H", n))
        else:
            buf.append(0xDD); buf.extend(struct.pack(">I", n))
        for item in obj:
            _pack_msgpack_into(item, buf)
    elif isinstance(obj, dict):
        n = len(obj)
        if n <= 15:
            buf.append(0x80 | n)
        elif n < 65536:
            buf.append(0xDE); buf.extend(struct.pack(">H", n))
        else:
            buf.append(0xDF); buf.extend(struct.pack(">I", n))
        for k, v in obj.items():
            _pack_msgpack_into(str(k), buf)
            _pack_msgpack_into(v, buf)
    else:
        _pack_msgpack_into(str(obj), buf)


def encode_msgpack(obj: Any) -> bytes:
    buf = bytearray()
    _pack_msgpack_into(obj, buf)
    return bytes(buf)


def _escape_ptr(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def build_rfc6902_patch(old: Any, new: Any, path: str = "") -> list[dict[str, Any]]:
    if old == new:
        return []
    if isinstance(old, dict) and isinstance(new, dict):
        ops: list[dict[str, Any]] = []
        for k in old.keys() - new.keys():
            ops.append({"op": "remove", "path": f"{path}/{_escape_ptr(k)}"})
        for k in new.keys() - old.keys():
            ops.append({"op": "add", "path": f"{path}/{_escape_ptr(k)}", "value": new[k]})
        for k in old.keys() & new.keys():
            if old[k] != new[k]:
                ops.extend(build_rfc6902_patch(old[k], new[k], f"{path}/{_escape_ptr(k)}"))
        return ops
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new) or len(new) > 120:
            return [{"op": "replace", "path": path or "/", "value": new}]
        diff_indices = [i for i in range(len(new)) if old[i] != new[i]]
        if len(diff_indices) > max(3, int(len(new) * 0.35)):
            return [{"op": "replace", "path": path or "/", "value": new}]
        ops = []
        for i in diff_indices:
            ops.extend(build_rfc6902_patch(old[i], new[i], f"{path}/{i}"))
        return ops
    return [{"op": "replace", "path": path or "/", "value": new}]


def compute_merkle_tree(payload: dict[str, Any]) -> dict[str, Any]:
    leaves = {k: _sha256_canonical(v) for k, v in sorted(payload.items()) if k != "_merkle"}
    return {"root": _sha256_canonical(leaves), "sections": leaves}


def _default_fallback_payload() -> dict[str, Any]:
    return {
        "reference_date": _current_kyiv_date(),
        "ministry": "Міністерство з відновлення, інфраструктури та транспорту України",
        "department": "Департамент морського та внутрішнього водного транспорту",
        "sar": {
            "distress24h": 0, "distressYtd": 0, "ops24h": 0, "opsYtd": 0,
            "rescued24h": 0, "rescuedYtd": 0, "escort24h": 0, "escortYtd": 0,
            "safety24h": 0, "safetyYtd": 0, "unitsOnDuty": 0, "unitsTotal": 1,
        },
        "vesselsSummary": {"total": 0, "isscIssued": 0},
        "operatingPorts": [], "channels": [], "allPortsRegistry": [],
        "portFacilities": [], "sarUnits": [], "sarKpiDetails": {},
        "vesselBreakdown": [], "portCargoStats": [], "vesselCallsByPort": [],
        "corridorStats": [], "canalQueues": [], "attacksLatest": None,
        "attacksRecent": [], "ampuIncidents": [], "vesselDamageMonitor": None,
        "dataportMeta": {},
    }


def _dedupe_by(items: list[dict[str, Any]], key_fn: Callable[[dict[str, Any]], str]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in items:
        key = key_fn(item).strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _classify_cluster(port_name: str, explicit_cluster: str | None = None) -> str:
    if explicit_cluster and explicit_cluster.strip():
        return explicit_cluster.strip()
    low = (port_name or "").lower()
    if re.search(r"(одес|чорномор|південн)", low):
        return "Велика Одеса"
    if re.search(r"(ізмаїл|рені|усть-дунайськ)", low):
        return "Дунайський кластер"
    return "Інші порти"


def _parse_event_sort_key(time_str: str) -> tuple[int, int, int, int, int]:
    s = str(time_str or "").strip()
    m = re.search(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?(?:\D+(\d{1,2}):(\d{2}))?", s)
    if not m:
        return (0, 0, 0, 0, 0)
    day = int(m.group(1)); month = int(m.group(2))
    year = int(m.group(3)) if m.group(3) else datetime.now(KYIV_TZ).year
    hour = int(m.group(4)) if m.group(4) else 0
    minute = int(m.group(5)) if m.group(5) else 0
    return (year, month, day, hour, minute)


def sanitize_corridor_stats(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_period: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        if isinstance(r, dict):
            by_period[str(r.get("period") or r.get("latest_date") or "")].append(r)

    cleaned: list[dict[str, Any]] = []
    for _, group in by_period.items():
        active_sigs = {
            (round(float(r.get("total_kt") or 0), 2), round(float(r.get("grain_kt") or 0), 2))
            for r in group if int(r.get("vessels_count") or 0) > 0
        }
        seen_ports: set[str] = set()
        for r in group:
            pname = str(r.get("port_name") or "").strip()
            plow = pname.lower()
            vcnt = int(r.get("vessels_count") or 0)
            sig = (round(float(r.get("total_kt") or 0), 2), round(float(r.get("grain_kt") or 0), 2))
            if vcnt == 0 and plow in OCCUPIED_OR_CLOSED_CORRIDOR_PORTS and sig in active_sigs:
                continue
            if plow in seen_ports:
                continue
            seen_ports.add(plow)
            cleaned.append(r)
    cleaned.sort(key=lambda x: (str(x.get("period") or ""), float(x.get("total_kt") or 0)), reverse=True)
    return cleaned


def validate_dashboard_payload(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["Payload must be a JSON object."]
    for key in (
        "reference_date", "ministry", "department", "sar", "operatingPorts",
        "channels", "allPortsRegistry", "portFacilities", "sarUnits",
        "sarKpiDetails", "vesselBreakdown",
    ):
        if key not in payload:
            errors.append(f"Missing required key: {key}")
    sar = payload.get("sar")
    if not isinstance(sar, dict):
        errors.append("Field 'sar' must be an object.")
    else:
        on_duty, total_units = sar.get("unitsOnDuty", 0), sar.get("unitsTotal", 0)
        if not isinstance(on_duty, int) or not isinstance(total_units, int) or total_units <= 0:
            errors.append("SAR units must be positive integers.")
        elif on_duty < 0 or on_duty > total_units:
            errors.append("SAR unitsOnDuty must be between 0 and unitsTotal.")
    return errors


def _build_headers(api_key: str, schema: str = "public", extra: dict[str, str] | None = None) -> dict[str, str]:
    headers: dict[str, str] = {"apikey": api_key, "Accept": "application/json"}
    if api_key.count(".") == 2:
        headers["Authorization"] = f"Bearer {api_key}"
    if schema and schema != "public":
        headers["Accept-Profile"] = schema
        headers["Content-Profile"] = schema
    if extra:
        headers.update(extra)
    return headers


def _fetch_table(
    supabase_url: str,
    api_key: str,
    table: str,
    order_by: str = "sort_order.asc",
    schema: str = "public",
    paginate: bool = True,
) -> list[dict[str, Any]]:
    base_url = f"{supabase_url.rstrip('/')}/rest/v1/{quote(table)}?select=*"
    if order_by:
        base_url += f"&order={quote(order_by)}"
    all_rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        extra = {"Range-Unit": "items", "Range": f"{offset}-{offset + PAGE_SIZE - 1}"}
        req = Request(base_url, headers=_build_headers(api_key, schema=schema, extra=extra))
        try:
            with urlopen(req, timeout=25) as resp:
                parsed = json.loads(resp.read().decode("utf-8"))
                batch = parsed if isinstance(parsed, list) else []
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} fetching {schema}.{table}: {detail}") from exc
        all_rows.extend(batch)
        if not paginate or len(batch) < PAGE_SIZE:
            break
        offset += PAGE_SIZE
    return all_rows


def _try_fetch_optional_table(
    supabase_url: str, api_key: str, table: str, order_by: str = "id.asc", schema: str = "public"
) -> list[dict[str, Any]] | None:
    try:
        return _fetch_table(supabase_url, api_key, table, order_by=order_by, schema=schema)
    except Exception:
        return None


def _discover_openapi_tables(supabase_url: str, api_key: str, schema: str = "public") -> dict[str, list[str]]:
    """Повертає {table_name: [columns...]} через PostgREST OpenAPI."""
    url = f"{supabase_url.rstrip('/')}/rest/v1/"
    headers = _build_headers(api_key, schema=schema, extra={"Accept": "application/openapi+json"})
    try:
        with urlopen(Request(url, headers=headers), timeout=15) as resp:
            spec = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return {}

    defs = spec.get("definitions") or (spec.get("components") or {}).get("schemas") or {}
    out: dict[str, list[str]] = {}
    for name, meta in defs.items():
        if isinstance(meta, dict) and isinstance(meta.get("properties"), dict):
            out[name] = list(meta["properties"].keys())
    if not out and isinstance(spec.get("paths"), dict):
        for p in spec["paths"].keys():
            t = p.strip("/")
            if t and not t.startswith("rpc/"):
                out[t] = []
    return out


def _try_call_rpc(supabase_url: str, api_key: str, rpc_name: str, schema: str = "ops_hub") -> Any | None:
    url = f"{supabase_url.rstrip('/')}/rest/v1/rpc/{quote(rpc_name)}"
    req = Request(url, data=b"{}", headers=_build_headers(api_key, schema=schema, extra={"Content-Type": "application/json"}), method="POST")
    try:
        with urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _push_dataport_snapshot_to_ops_hub(main_url: str, service_key: str, ext_data: dict[str, Any]) -> bool:
    url = f"{main_url.rstrip('/')}/rest/v1/dataport_snapshot?on_conflict=id"
    body = {
        "id": 1,
        "cargo_stats": ext_data.get("portCargoStats") or [],
        "vessel_calls": ext_data.get("vesselCallsByPort") or [],
        "corridor_by_port": ext_data.get("corridorStats") or [],
        "attacks_latest": ext_data.get("attacksLatest"),
        "attacks_recent": ext_data.get("attacksRecent") or [],
        "updated_at": _current_iso_timestamp(),
    }
    headers = _build_headers(service_key, schema="ops_hub", extra={"Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"})
    try:
        with urlopen(Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers, method="POST"), timeout=20):
            return True
    except Exception:
        return False


def _build_vessels_summary_and_breakdown(
    supabase_url: str, api_key: str, breakdown_rows: list[dict[str, Any]],
    fallback_summary: dict[str, Any], fallback_breakdown: list[dict[str, Any]],
) -> tuple[dict[str, int], list[dict[str, Any]]]:
    conv_rows = _try_fetch_optional_table(supabase_url, api_key, "convention_vessels", "id.asc")
    if conv_rows:
        active_rows = _dedupe_by([r for r in conv_rows if r.get("is_active") is not False], lambda r: str(r.get("name") or r.get("id") or ""))
        if active_rows:
            total_v = len(active_rows)
            bad_tokens = ("недійсн", "анульов", "призупин", "відмов")
            issc_cnt = sum(
                1 for r in active_rows
                if str(r.get("cert_expiry") or "").strip() and not any(bad in str(r.get("conclusion") or "").lower() for bad in bad_tokens)
            )
            return (
                {"total": total_v, "isscIssued": issc_cnt},
                [{"category": "Конвенційні судна під прапором України (SOLAS гл. XI-2)", "total": total_v, "issc": issc_cnt, "flag": "Україна", "note": f"Активних: {total_v}, ISSC: {issc_cnt}"}],
            )
    clean_rows = _dedupe_by(breakdown_rows, lambda r: f"{r.get('category', '')}|{r.get('flag', '')}")
    if clean_rows:
        tv = sum(int(v["total"]) for v in clean_rows); ti = sum(int(v["issc"]) for v in clean_rows)
        if tv > 0:
            return {"total": tv, "isscIssued": ti}, clean_rows
    return (
        {"total": int(fallback_summary.get("total", 0)), "isscIssued": int(fallback_summary.get("isscIssued", 0))},
        _dedupe_by(fallback_breakdown, lambda r: f"{r.get('category', '')}|{r.get('flag', '')}"),
    )


def _is_grain_metric(metric_type: str) -> bool:
    mt = (metric_type or "").lower()
    return bool(re.search(r"(зерн|grain)", mt)) and not bool(re.search(r"(не\s*зерн|non.?grain|інш|other)", mt))


def _aggregate_dataport_direct(dp_url: str, dp_key: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    meta: dict[str, str] = {}

    cargo_rows = _try_fetch_optional_table(dp_url, dp_key, "v_cargo_analytics", "fact_id.asc")
    if cargo_rows is not None:
        agg: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
            lambda: {"latest_date": "", "total_kt": 0.0, "export_kt": 0.0, "import_kt": 0.0, "transit_kt": 0.0, "cabotage_kt": 0.0, "grain_kt": 0.0, "prev_year_kt": 0.0}
        )
        max_d = ""
        teu_total = 0.0
        cargo_groups: dict[str, float] = defaultdict(float)
        for r in cargo_rows:
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_d:
                max_d = rdate

        for r in cargo_rows:
            unit_low = str(r.get("unit") or "тис. тонн").lower()
            if "teu" in unit_low:
                teu_total += float(r.get("volume") or 0.0)
                continue
            port = str(r.get("port_name") or "").strip()
            if not port:
                continue
            rdate = str(r.get("report_date") or "")[:10]
            cluster = _classify_cluster(port, r.get("cluster"))
            period = rdate[:7] if len(rdate) >= 7 else str(r.get("period_str") or "")
            vol = float(r.get("volume") or 0.0)
            b = agg[(port, cluster, period)]
            if rdate > b["latest_date"]:
                b["latest_date"] = rdate
            b["total_kt"] += vol
            b["prev_year_kt"] += float(r.get("volume_prev_year") or 0.0)
            d = str(r.get("direction") or "").lower()
            if "експорт" in d: b["export_kt"] += vol
            elif "імпорт" in d: b["import_kt"] += vol
            elif "транзит" in d: b["transit_kt"] += vol
            elif "внутр" in d: b["cabotage_kt"] += vol
            g1 = str(r.get("group_level_1") or "Інше").strip()
            if max_d and period == max_d[:7]:
                cargo_groups[g1] += vol
            if "зерн" in (g1 + " " + str(r.get("group_level_2") or "")).lower():
                b["grain_kt"] += vol

        stats = [{"port_name": k[0], "cluster_name": k[1], "period": k[2], "latest_date": v["latest_date"], **{mk: round(float(mv), 2) for mk, mv in v.items() if mk != "latest_date"}} for k, v in agg.items()]
        stats.sort(key=lambda x: (x["period"], x["total_kt"]), reverse=True)
        out["portCargoStats"] = stats
        if max_d:
            meta["cargoLatestDate"] = max_d
        out["cargoNomenclature"] = sorted([{"group": k, "kt": round(v, 2)} for k, v in cargo_groups.items()], key=lambda x: x["kt"], reverse=True)[:12]
        out["teuTotal"] = round(teu_total, 1)

    v_rows = _try_fetch_optional_table(dp_url, dp_key, "v_port_vessels", "report_date.desc,port_name.asc")
    if v_rows is not None:
        v_agg: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(lambda: {"vessels_count": 0, "latest_date": ""})
        max_cd = ""
        for r in v_rows:
            port = str(r.get("port_name") or "").strip()
            if not port: continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_cd: max_cd = rdate
            b = v_agg[(port, _classify_cluster(port, r.get("cluster")), rdate[:7] if len(rdate) >= 7 else str(r.get("period_str") or ""))]
            b["vessels_count"] += int(r.get("vessels_count") or 0)
            if rdate > b["latest_date"]: b["latest_date"] = rdate
        calls = [{"port_name": k[0], "cluster_name": k[1], "period": k[2], "latest_date": v["latest_date"], "vessels_count": v["vessels_count"]} for k, v in v_agg.items()]
        calls.sort(key=lambda x: (x["period"], x["vessels_count"]), reverse=True)
        out["vesselCallsByPort"] = calls
        if max_cd: meta["callsLatestDate"] = max_cd

    cc_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_cargo", "report_date.desc,port_name.asc")
    cv_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_vessels", "report_date.desc,port_name.asc")
    if cc_rows is not None or cv_rows is not None:
        c_slices: dict[tuple[str, str], dict[str, Any]] = defaultdict(lambda: {"total_explicit": 0.0, "total_all": 0.0, "grain_kt": 0.0, "vessels_count": 0, "latest_date": ""})
        max_crd = ""
        for r in cc_rows or []:
            port = str(r.get("port_name") or "").strip()
            if not port: continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_crd: max_crd = rdate
            b = c_slices[(port, rdate[:7] if len(rdate) >= 7 else str(r.get("period_str") or ""))]
            if rdate > b["latest_date"]: b["latest_date"] = rdate
            mt = str(r.get("metric_type") or "").lower(); vol = float(r.get("volume") or 0.0)
            b["total_all"] += vol
            if re.search(r"(всього|total|загалом)", mt): b["total_explicit"] += vol
            if _is_grain_metric(mt): b["grain_kt"] += vol
        for r in cv_rows or []:
            port = str(r.get("port_name") or "").strip()
            if not port: continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_crd: max_crd = rdate
            b = c_slices[(port, rdate[:7] if len(rdate) >= 7 else str(r.get("period_str") or ""))]
            if rdate > b["latest_date"]: b["latest_date"] = rdate
            b["vessels_count"] += int(r.get("vessels_count") or 0)
        corr_list = []
        for (port, period), d in c_slices.items():
            tot = round(d["total_explicit"] if d["total_explicit"] > 0 else d["total_all"], 2)
            grn = round(d["grain_kt"], 2); vcnt = int(d["vessels_count"])
            if tot == 0 and vcnt == 0: continue
            corr_list.append({"port_name": port, "period": period, "latest_date": d["latest_date"], "total_kt": tot, "grain_kt": grn, "non_grain_kt": round(max(0.0, tot - grn), 2), "vessels_count": vcnt})
        out["corridorStats"] = sanitize_corridor_stats(corr_list)
        if max_crd: meta["corridorLatestDate"] = max_crd

    atk_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_attacks", "attack_date.desc")
    if atk_rows:
        out["attacksRecent"] = atk_rows[:200]; out["attacksLatest"] = atk_rows[0]
        if atk_rows[0].get("attack_date"): meta["attacksLatestDate"] = str(atk_rows[0]["attack_date"])[:10]
    out["dataportMeta"] = meta
    return out


def _vdm_parse_identifiers(vessel_raw: str) -> tuple[str, str, str, str]:
    raw = re.sub(r"\s+", " ", str(vessel_raw or "")).strip()
    imo_m = re.search(r"(?:IMO|ІМО|ИМО)[\s:№-]*?(\d{6,7})", raw, re.I)
    mmsi_m = re.search(r"(?:MMSI|ММSI|MMSA)[\s:№-]*?(\d{9})", raw, re.I)

    flag = "Не вказано"
    fm = re.search(r"(?:прапор|прап\.?|пр\.?)[\s:—-]*([А-ЯІЇЄҐA-Za-z&'\s-]+?)(?=[,);\n]|$)", raw, re.I)
    if fm:
        fl = re.sub(r"судновласник.*", "", fm.group(1), flags=re.I)
        fl = re.sub(r"порт приписки.*", "", fl, flags=re.I)
        fl = re.sub(r"агент.*", "", fl, flags=re.I).strip()
        fmap = {
            "ПАНАМА": "Панама", "ПАНAМА": "Панама", "MOLDOVA": "Молдова", "УКРАЇНА": "Україна",
            "COMOROS": "Коморські о-ви", "КОМОРСЬКІ ОСТРОВИ": "Коморські о-ви", "КОМОРСЬКІ О-ВИ": "Коморські о-ви",
            "ST. KITTIS & NEVIS": "Сент-Кіттс і Невіс", "СЕНТ-КІТТС І НЕВІС": "Сент-Кіттс і Невіс",
            "СЛОВАКІЯ": "Словаччина", "СЛОВАЧЧИНА": "Словаччина", "ТУРЕЧИНА": "Туреччина", "ТУРЕЧЧИНА": "Туреччина",
            "ДОМІНІКАНО": "Домінікана", "РОСІЙСЬКА ФЕДЕРАЦІЯ": "Росія", "РОСІЯ": "Росія",
            "ANTIGUA&BARBUDA": "Антигуа і Барбуда", "АНТИГУА І БАРБУДА": "Антигуа і Барбуда",
            "САН МАРІНО": "Сан-Маріно", "САН-МАРІНО": "Сан-Маріно", "САН-МАРИНО": "Сан-Маріно",
            "МАРШАЛОВІ ОСТРОВИ": "Маршаллові о-ви", "МАРШАЛОВІ О-ВИ": "Маршаллові о-ви",
            "САН-ТОМЕ ПРІНСІПІ": "Сан-Томе і Прінсіпі", "ОСТРІВ МЕН": "Острів Мен", "О-ВИ КУКА": "О-ви Кука",
            "БАГАМСЬКІ ОСТРОВИ": "Багамські острови", "КАЙМАНОВІ ОСТРОВИ": "Кайманові о-ви", "КАЙМАНОВІ О-ВИ": "Кайманові о-ви",
            "СЬЄРРА-ЛЕОНЕ": "Сьєрра-Леоне", "СЕНТ-ВІНСЕНТ І ГРЕНАДІНИ": "Сент-Вінсент і Гренадіни",
            "ГВІНЕЯ-БІСАУ": "Гвінея-Бісау", "ЛІБЕРІЯ": "Ліберія",
        }
        flag = fmap.get(fl.upper(), (fl[0].upper() + fl[1:]) if len(fl) > 2 else "Не вказано")

    if flag == "Не вказано":
        low = raw.lower()
        ua_tokens = (
            "ампу", "удп", "мтп", "укрзалізниц", "укррічфлот", "держгідрографі", "нібулон",
            "дунайсудо", "дунайсудно", "краншип", "sru", "rsu", "приписки одеса", "спк-",
            "плк ", "пс-361", "дм-", "прп-52", "маріуполець", "даніс", "рб-23", "шляховик",
            "орлик", "еколог", "одесос", "савєльєв", "яковцев", "іванов", "срібний", "нарзан",
            "туман", "сакен", "буран-2", "стребко", "планета", "эллада", "дунай", "киевская",
        )
        if any(t in low for t in ua_tokens):
            flag = "Україна"

    head = raw.split("(")[0]
    head = re.sub(r"(?:морський\s+агент|агент|портовий\s+оператор|судновласник|власник)\b.*", "", head, flags=re.I).strip()
    qm = re.search(r'[«"]([^»"]+)[»"]', head)
    if qm:
        name = qm.group(1).strip()
    else:
        name = re.sub(
            r"^(?:т[/\\]х|судно-паром|судно|танкер|суховантаж|контейнеровоз|балкер|буксир-штовхач|портовий буксир|морський буксир|річковий буксир|буксир|м/б|несамохідна баржа|самохідна баржа|баржа-проставка|баржа|плавкран|плавучий кран|плавпричал|плавучий причал|ліхтер|земснаряд|шаланда|газовоз|лоцманський катер|ЛК|промірочний катер|водолазний бот|водоналивне судно|пошуково-рятувальне судно|мале гідрографічне судно|МГС|катер|паром|криголам)\s*",
            "",
            head,
            flags=re.I,
        ).strip()
    return (name or head[:40] or raw[:40]), (imo_m.group(1) if imo_m else ""), (mmsi_m.group(1) if mmsi_m else ""), flag


def _vdm_parse_casualties(casualties_raw: str, damage_raw: str) -> tuple[int, int, int]:
    txt = (str(casualties_raw or "") + "\n" + str(damage_raw or "")).lower()
    txt = re.sub(r"\d{1,2}\.\d{1,2}\.\d{2,5}", " ", txt)
    txt = re.sub(r"\d{1,2}:\d{2}", " ", txt)
    txt = re.sub(r"\b\d{4}\s*р\.?\s*н\.?", " ", txt)
    txt = re.sub(r"(?:прк|плрк|лікарн[а-яіїєґ']*|причал[а-яіїєґ']*|трюм[а-яіїєґ']*|№)\s*[-–—№]?\s*\d+|\b\d+\s*класу", " ", txt, flags=re.I)
    txt = re.sub(r"врятовано\s+\d+\s+з\s+\d+\s+член[а-яіїєґ']*\s+екіпажу", " ", txt, flags=re.I)
    txt = re.sub(r"(?:екіпаж|на борту(?:\s+знаходилось)?)\s*[-–—:]?\s*\d+\s*(?:осіб|особи|член[а-яіїєґ']*)", " ", txt, flags=re.I)
    txt = re.sub(r"(\d+\s*(?:осіб|особи|людин[аи]?))\s*\([^)]*\)", r"\1", txt, flags=re.I)
    txt = re.sub(r"(загибл[а-яіїєґ']*|загину[а-яіїєґ']*|поранен[а-яіїєґ']*|постраждал[а-яіїєґ']*|безвіст[іи]|госпіталізован[а-яіїєґ']*)(?=\s+\d)", r"\1; ", txt, flags=re.I)

    word_nums = [
        ("один|одного|одному", "1"), ("два|двоє|двох", "2"), ("три|троє|трьох", "3"),
        ("чотири|чотирьох", "4"), ("п['’]?ять|п['’]?ятьох", "5"), ("шість|шістьох|шістьом", "6"),
        ("сім|сімох", "7"), ("вісім|вісьмох", "8"), ("дев['’]?ять|дев['’]?ятьох", "9"), ("десять|десятьох", "10"),
    ]
    for pat, num in word_nums:
        txt = re.sub(rf"(^|[\s(,;:])(?:{pat})(?=[\s),.;:]|$)", rf"\g<1>{num}", txt, flags=re.I)

    no_killed = bool(re.search(r"(?:загибл[а-яіїєґ']*|жертв)\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\s+(?:жертв|загиблих)", txt, re.I))
    no_injured = bool(re.search(r"(?:постраждал[а-яіїєґ']*|поранен[а-яіїєґ']*)\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\s+постраждалих", txt, re.I))
    killed = injured = missing = 0

    if not no_killed:
        td = re.search(r"загальна\s+кількість\s+загиблих\s*[-–—:]?\s*(\d+)", txt, re.I)
        if td:
            killed = int(td.group(1))
        else:
            k_re = re.compile(r"(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,35}?(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*)|(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*|тіл[ао]?\s*(?:всіх\s*)?)\s*[-–—:]?\s*(\d+)", re.I)
            for m in k_re.finditer(txt):
                n = int(m.group(1) or m.group(2) or 0)
                if 0 < n < 100:
                    killed += n
            if not killed and ("загинув" in txt or "загинуло" in txt or "загиблі" in txt or "помер від ран" in txt):
                killed = 1

    if not no_injured:
        ti = re.search(r"(?:загальна\s+)?кількість\s+постраждалих(?:\s+на\s+борту)?\s*(?:становить|[-–—:])?\s*(\d+)", txt, re.I)
        if ti:
            injured = int(ti.group(1))
        else:
            i_re = re.compile(r"(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,35}?(?:поранен[а-яіїєґ']*|постражд[а-яіїєґ']*|травмов[а-яіїєґ']*|контуз[а-яіїєґ']*|госпіталіз[а-яіїєґ']*|у тяжкому стані|надано допомогу)|(?:поранено|поранення отримал[а-яіїєґ']*|постраждал[ои]|травмовано|госпіталізовано)\s*[-–—:]?\s*(\d+)", re.I)
            for m in i_re.finditer(txt):
                n = int(m.group(1) or m.group(2) or 0)
                if 0 < n < 100:
                    injured += n
            if not injured and ("поранен" in txt or "контуз" in txt or "травмов" in txt):
                injured = 1

    mm = re.search(r"(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,20}?зникл[а-яіїєґ']*\s*безвіст", txt, re.I)
    if mm:
        missing = int(mm.group(1))
    elif "зникл" in txt and "безвіст" in txt:
        missing = 1
    return killed, injured, missing


def _vdm_detect_status(status_raw: str, measures_raw: str, damage_raw: str, status_fill: str) -> str:
    txt = (str(status_raw or "") + " " + str(measures_raw or "") + " " + str(damage_raw or "")).lower()
    txt = re.sub(r"загроза\s+затоплення[^.\n;]{0,30}відсутн[а-яіїєґ']*", " ", txt, flags=re.I)
    txt = re.sub(r"(?:з\s+метою|для)\s+(?:уникнення|недопущення)\s+(?:повно\w*\s+|загрози\s+)?затоплення", " ", txt, flags=re.I)
    if any(t in txt for t in ("затонул", "у затопленому", "в затонулому", "затоплення", "лягло на ґрунт", "ліг на грунт", "лягло на правий борт", "притопленому", "перекинулося", "пп - затонув", "згоріло внаслідок")):
        return "Затонуло / На ґрунті"
    if any(t in txt for t in ("захоплене", "зникла з радару", "виведені", "місцезнаходження судна, на теперішній час невідоме", "інформація про стан та місце перебування судна - відсутня", "повністю виведено з ладу")):
        return "Захоплено / Невідомо"
    if any(t in txt for t in ("не в морехідному", "аварійному стані", "виведено з експлуатації", "знищено")) and "вийшло з порту" not in txt and "вийшов з порту" not in txt:
        return "Аварійний стан / Без ходу"
    if any(t in txt for t in ("вийшло з порту", "вийшов з порту", "вийшло в рейс", "продовжило рух", "продовжив рух", "прибуло в", "в експлуатації", "відремонтовано", "покинув", "вийшло з коридору", "залишило порт")):
        return "Вийшло з порту / В експлуатації"
    return "Затонуло / На ґрунті" if status_fill == "#D0CECE" else "На плаву (в порту / відстій)"


def _vdm_classify_fleet(vraw: str, craw: str, from_color: str) -> str:
    v, c = str(vraw or "").lower(), str(craw or "").lower()
    if any(t in v for t in ("пошуково-рятувальн", "катамаран", "водолазн", "риболовец")):
        return "Інші"
    if from_color and not (from_color == "ТФ" and any(t in v for t in ("буксир", "баржа", "плавкран"))):
        return from_color
    if any(t in v for t in ("прп-", "плавпричал", "гтс", "ліхтер", "проставка")) or "буфер" in c or "проставк" in c:
        return "ГТС / Буфер"
    if any(t in v for t in ("буксир", "м/б", "лоцманськ", "лк ", "земснаряд", "плавкран", "спк-", "плк ", "водоналив", "промірочн", "пс-361", "буран", "еколог", "криголам", "гідрографіч")):
        return "ДФ"
    if any(t in v for t in ("паром", "шаланда", "бот ", "баржа")):
        return "ГТС / Буфер" if ("баласт" in c and "баржа" in v) else "Інші"
    return "ТФ"


def _vdm_vessel_key(name: str, imo: str, mmsi: str) -> str:
    if imo:
        return f"IMO:{imo}"
    if mmsi:
        return f"MMSI:{mmsi}"
    n = name.upper()
    for a, b in (
        ("«", ""), ("»", ""), ('"', ""), ("'", ""), ("`", ""),
        ("SAMRODDHI", "SAMRIDDHI"), ("CHASCAIS", "CASCAIS"), ("MIAMY", "MIAMI"), ("NATHAN", "NATAN"),
        ("ИЛЬЯ МУРОМЕЦ", "ІЛЛЯ МУРОМЕЦЬ"), ("ИНГУЛЬСКИЙ", "ІНГУЛЬСЬКИЙ"), ("ВОЛГОНЕФТЬ-25", "VOLGONEFT 25"),
    ):
        n = n.replace(a, b)
    return "NAME:" + re.sub(r"\s+", " ", n).strip()


def _normalize_vdm_rows(raw_rows: list[dict[str, Any]], as_of_override: str = "") -> dict[str, Any]:
    incidents: list[dict[str, Any]] = []
    vessel_hits: dict[str, int] = defaultdict(int)
    status_counts: dict[str, int] = defaultdict(int)
    year_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"commercial": 0, "other": 0, "total": 0})
    port_counts: dict[str, int] = defaultdict(int)
    weapon_counts: dict[str, int] = defaultdict(int)

    commercial_total = commercial_departed = sunk_grounded = very_serious = killed = wounded = missing = danube_count = 0

    for idx, r in enumerate(raw_rows):
        if not isinstance(r, dict):
            continue
        vraw = str(r.get("vessel_raw") or r.get("vessel_name") or "").strip()
        lraw = str(r.get("location_raw") or "").strip()
        draw = str(r.get("damage_raw") or "").strip()
        craw = str(r.get("casualties_raw") or "").strip()
        mraw = str(r.get("measures_raw") or "").strip()
        sraw = str(r.get("status_raw") or "").strip()
        cargo_raw = str(r.get("cargo_raw") or "").strip()
        from_color = str(r.get("category_from_color") or r.get("fleet_from_color") or r.get("fleet_type") or "").strip()
        status_fill = str(r.get("status_fill") or "").strip()
        sheet_name = str(r.get("sheet") or "").strip()

        vessel, imo, mmsi, flag = _vdm_parse_identifiers(vraw)
        v_key = _vdm_vessel_key(vessel, imo, mmsi)
        vessel_hits[v_key] += 1

        date_raw = str(r.get("incident_date") or r.get("attack_date") or r.get("date") or "")[:10]
        if not date_raw:
            for txt in (draw, lraw, vraw, sraw):
                m_dt = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", txt)
                if m_dt:
                    date_raw = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
                    break
        year = str(r.get("year") or (date_raw[:4] if re.match(r"^\d{4}", date_raw) else "Інше")).strip()
        if not date_raw and re.match(r"^\d{4}$", year):
            date_raw = f"{year}-01-01"

        port = str(r.get("port") or r.get("port_or_area") or "").strip()
        if not port and lraw:
            port = re.split(r"[,\n;]", lraw)[0].strip()
        port = port or "Не вказано"
        region = str(r.get("region") or r.get("cluster") or _classify_cluster(port + " " + lraw + " " + sheet_name)).strip()

        fleet_type = _vdm_classify_fleet(vraw, cargo_raw, from_color)
        status = _vdm_detect_status(sraw, mraw, draw, status_fill)
        k, w, m = _vdm_parse_casualties(craw, draw)

        low_d = draw.lower()
        if "бпла" in low_d or "дрон" in low_d or "шахед" in low_d: weapon = "БПЛА"
        elif "ракет" in low_d or "іскандер" in low_d or "оникс" in low_d or "х-" in low_d: weapon = "Ракета"
        elif "мін" in low_d: weapon = "Міна"
        elif "каб" in low_d or "авіа" in low_d: weapon = "Авіаудар / КАБ"
        elif "артил" in low_d or "рсзв" in low_d: weapon = "Артилерія / РСЗВ"
        else: weapon = re.split(r"[,\n;.]", draw)[0].strip()[:44] or "Невідомо"

        if fleet_type == "ТФ":
            commercial_total += 1
            if status == "Вийшло з порту / В експлуатації":
                commercial_departed += 1
            year_counts[year]["commercial"] += 1
        else:
            year_counts[year]["other"] += 1
        year_counts[year]["total"] += 1

        if status == "Затонуло / На ґрунті":
            sunk_grounded += 1
        if status in ("Затонуло / На ґрунті", "Захоплено / Невідомо") or k > 0 or m > 0:
            very_serious += 1
        if "дунай" in (region + " " + sheet_name).lower() or re.search(r"(ізмаїл|рені|усть-дунайськ|бистре)", (port + " " + lraw).lower()):
            danube_count += 1

        killed += k; wounded += w; missing += m
        status_counts[status] += 1; port_counts[port] += 1; weapon_counts[weapon] += 1

        incidents.append({
            "id": str(r.get("id") or r.get("seq") or f"VDM-{idx + 1}"),
            "date": date_raw, "year": year, "monthLabel": str(r.get("month_label") or ""),
            "vessel": vessel, "vKey": v_key, "imo": imo, "flag": flag, "fleetType": fleet_type,
            "port": port, "region": region, "status": status, "weapon": weapon,
            "killed": k, "wounded": w, "missing": m, "casualties": k + w + m,
            "isRepeat": False, "note": draw or sraw or mraw,
        })

    for inc in incidents:
        inc["isRepeat"] = vessel_hits[inc["vKey"]] >= 2
    repeat_vessels = sum(1 for cnt in vessel_hits.values() if cnt >= 2)
    repeat_hits = sum(cnt - 1 for cnt in vessel_hits.values() if cnt >= 2)

    incidents.sort(key=lambda x: (x["year"], x["date"], x["id"]), reverse=True)
    latest_date = as_of_override or next((i["date"] for i in incidents if i["date"] and not i["date"].endswith("-01-01")), "")

    return {
        "source": "VesselDamageMonitor",
        "asOfDate": latest_date,
        "syncedAt": _current_kyiv_timestamp(),
        "summary": {
            "totalIncidents": len(incidents),
            "uniqueVessels": len(vessel_hits),
            "repeatVessels": repeat_vessels,
            "repeatHits": repeat_hits,
            "commercialFleet": commercial_total,
            "commercialDeparted": commercial_departed,
            "sunkOrGrounded": sunk_grounded,
            "verySeriousImo": very_serious,
            "casualtiesTotal": killed + wounded + missing,
            "killed": killed, "wounded": wounded, "missing": missing,
            "danubeCluster": danube_count,
        },
        "statusBreakdown": sorted([{"label": k, "count": v} for k, v in status_counts.items()], key=lambda x: x["count"], reverse=True),
        "yearlyDynamics": [{"year": y, **d} for y, d in sorted(year_counts.items())],
        "topPorts": sorted([{"port": k, "count": v} for k, v in port_counts.items()], key=lambda x: x["count"], reverse=True)[:10],
        "weaponsBreakdown": sorted([{"label": k, "count": v} for k, v in weapon_counts.items()], key=lambda x: x["count"], reverse=True)[:8],
        "incidents": incidents,
    }


def _score_vdm_candidate(table_name: str, cols: list[str]) -> int:
    if table_name in KNOWN_NON_VDM_TABLES:
        return -100
    tlow = table_name.lower()
    clow = {c.lower() for c in cols}
    score = 0
    if any(k in tlow for k in ("vdm", "damage", "vessel_incident", "ship_incident", "attack")):
        score += 5
    elif "incident" in tlow:
        score += 3
    if clow & {"vessel_name", "ship_name", "vessel"}: score += 3
    if clow & {"incident_date", "attack_date", "damage_date", "event_date"}: score += 3
    if clow & {"imo", "imo_number"}: score += 2
    if clow & {"killed", "wounded", "casualties", "missing"}: score += 2
    if clow & {"weapon", "weapon_type", "fleet_type", "current_status", "vessel_status"}: score += 2
    return score


def _fetch_vdm_integration(
    main_url: str, main_key: str, fallback_vdm: dict[str, Any] | None
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    vdm_json_url = os.environ.get("VDM_JSON_URL", "").strip() or DEFAULT_VDM_JSON_URL
    vdm_url = os.environ.get("VDM_SUPABASE_URL", "").strip() or DEFAULT_VDM_URL or main_url
    vdm_key = (
        os.environ.get("VDM_SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.environ.get("VDM_SUPABASE_ANON_KEY", "").strip() or DEFAULT_VDM_KEY
        or main_key
        or DEFAULT_MAIN_ANON_KEY
    )
    vdm_table = os.environ.get("VDM_SUPABASE_TABLE", "").strip() or DEFAULT_VDM_TABLE

    if vdm_json_url:
        try:
            with urlopen(Request(vdm_json_url, headers={"Accept": "application/json"}), timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and "incidents" in data and "summary" in data:
                return data, {"table": "VesselDamageMonitor (JSON)", "ok": True, "rows": len(data["incidents"]), "note": "VDM_JSON_URL"}
            if isinstance(data, list):
                norm = _normalize_vdm_rows(data)
                return norm, {"table": "VesselDamageMonitor (JSON)", "ok": True, "rows": len(data), "note": "VDM_JSON_URL"}
        except Exception as exc:
            return fallback_vdm, {"table": "VesselDamageMonitor", "ok": False, "rows": 0, "note": f"VDM_JSON_URL error: {exc}"}

    candidates: list[tuple[str, str]] = []
    if vdm_table:
        if "." in vdm_table:
            sc, tb = vdm_table.split(".", 1)
            candidates.append((sc, tb))
        else:
            candidates.extend([("public", vdm_table), ("ops_hub", vdm_table), ("vdm", vdm_table)])

    # OpenAPI автовиявлення таблиць VDM у public, ops_hub, vdm
    discovered_names: list[str] = []
    for schema in ("public", "ops_hub", "vdm"):
        schema_defs = _discover_openapi_tables(vdm_url, vdm_key, schema=schema)
        scored = sorted(
            ((_score_vdm_candidate(t, cols), t) for t, cols in schema_defs.items()),
            reverse=True,
        )
        for sc_val, t in scored:
            discovered_names.append(f"{schema}.{t}")
            if sc_val >= 4 and (schema, t) not in candidates:
                candidates.append((schema, t))

    for fallback_tbl in ("v_incidents", "vessel_incidents", "incidents", "damaged_vessels", "vessel_damage_incidents", "ship_incidents", "vdm_incidents"):
        for sc in ("public", "ops_hub"):
            if (sc, fallback_tbl) not in candidates:
                candidates.append((sc, fallback_tbl))

    last_err = "Таблицю VDM не знайдено"
    for sc, tbl in candidates:
        try:
            rows = _fetch_table(vdm_url, vdm_key, tbl, order_by="", schema=sc)
            if isinstance(rows, list) and rows:
                sample_keys = {k.lower() for k in rows[0].keys()} if isinstance(rows[0], dict) else set()
                if sample_keys & {"vessel_name", "ship_name", "vessel", "vessel_raw", "imo", "incident_date", "attack_date", "location_raw"} or tbl == vdm_table:
                    as_of = ""
                    meta_rows = _try_fetch_optional_table(vdm_url, vdm_key, "app_meta", "key.asc", schema=sc)
                    for mr in (meta_rows or []):
                        if mr.get("key") == "qa_snapshot" and isinstance(mr.get("value"), dict):
                            sm = mr["value"].get("sheetMeta") or {}
                            dates = [str(v.get("asOf") or "") for v in sm.values() if isinstance(v, dict)]
                            for ds in dates:
                                dm = re.search(r"(\d{2}\.\d{2}\.\d{4})", ds)
                                if dm: as_of = dm.group(1)
                    norm = _normalize_vdm_rows(rows, as_of_override=as_of)
                    return norm, {"table": f"VesselDamageMonitor ({sc}.{tbl})", "ok": True, "rows": len(rows), "note": "Синхронізовано автоматично"}
        except Exception as exc:
            last_err = str(exc)

    disc_hint = (", ".join(discovered_names[:12])) if discovered_names else "OpenAPI недоступний"
    return fallback_vdm, {
        "table": "VesselDamageMonitor",
        "ok": False,
        "rows": len((fallback_vdm or {}).get("incidents") or []),
        "note": f"{last_err[:160]} | Виявлені таблиці: {disc_hint}",
    }


def _derive_dataport_meta(ext: dict[str, Any]) -> dict[str, str]:
    meta = dict(ext.get("dataportMeta") or {})
    for key, arr_name in (("cargoLatestDate", "portCargoStats"), ("callsLatestDate", "vesselCallsByPort"), ("corridorLatestDate", "corridorStats")):
        if not meta.get(key):
            dates = [str(r.get("latest_date") or r.get("period") or "") for r in (ext.get(arr_name) or []) if r.get("latest_date") or r.get("period")]
            if dates:
                meta[key] = max(dates)
    if not meta.get("attacksLatestDate") and isinstance(ext.get("attacksLatest"), dict):
        ad = str(ext["attacksLatest"].get("attack_date") or ext["attacksLatest"].get("event_date") or "")[:10]
        if ad:
            meta["attacksLatestDate"] = ad
    return meta


def _fetch_ops_hub_view(main_url: str, key: str, view: str) -> tuple[list[dict[str, Any]] | None, str]:
    try:
        return _fetch_table(main_url, key, view, order_by="", schema="ops_hub"), ""
    except Exception as exc:
        return None, str(exc)[:300]


def _collect_extended_integrations(
    main_url: str, main_key: str, main_service_key: str, fallback: dict[str, Any]
) -> dict[str, Any]:
    ext: dict[str, Any] = {
        "portCargoStats": fallback.get("portCargoStats", []),
        "vesselCallsByPort": fallback.get("vesselCallsByPort", []),
        "corridorStats": sanitize_corridor_stats(fallback.get("corridorStats", [])),
        "canalQueues": fallback.get("canalQueues", []),
        "attacksLatest": fallback.get("attacksLatest"),
        "attacksRecent": fallback.get("attacksRecent", []),
        "ampuIncidents": fallback.get("ampuIncidents", []),
        "vesselDamageMonitor": fallback.get("vesselDamageMonitor"),
        "dataportMeta": fallback.get("dataportMeta", {}),
    }

    ops_sources: list[dict[str, Any]] = []
    ops_key = main_service_key or main_key
    if main_url and ops_key:
        for view, target in (("v_canal_queues", "canalQueues"), ("v_ampu_incidents", "ampuIncidents")):
            rows, err = _fetch_ops_hub_view(main_url, ops_key, view)
            if rows is None:
                ops_sources.append({"table": f"ops_hub.{view}", "ok": False, "rows": 0, "note": err})
            else:
                if target == "ampuIncidents":
                    rows = _dedupe_by(rows, lambda x: f"{x.get('report_date', '')}|{x.get('report_time', '')}|{x.get('port_or_area', '')}|{x.get('category', '')}|{str(x.get('description', ''))[:60]}")
                ext[target] = rows
                ops_sources.append({"table": f"ops_hub.{view}", "ok": True, "rows": len(rows), "note": "Завантажено з Ops-Reporting"})

    vdm_data, vdm_diag = _fetch_vdm_integration(main_url, ops_key, fallback.get("vesselDamageMonitor"))
    ext["vesselDamageMonitor"] = vdm_data
    ops_sources.append(vdm_diag)
    ext["opsReportingSync"] = {"at": _current_kyiv_timestamp(), "sources": ops_sources}

    dp_url = os.environ.get("DATAPORT_SUPABASE_URL", "").strip() or DEFAULT_DATAPORT_URL
    dp_key = (
        os.environ.get("DATAPORT_SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.environ.get("DATAPORT_SUPABASE_ANON_KEY", "").strip()
        or DEFAULT_DATAPORT_KEY
    )
    if dp_url and dp_key:
        dp_data = _aggregate_dataport_direct(dp_url, dp_key)
        ext.update(dp_data)
        ext["corridorStats"] = sanitize_corridor_stats(ext.get("corridorStats", []))
        ext["dataportMeta"] = _derive_dataport_meta(ext)
        if main_url and main_service_key and dp_data:
            _push_dataport_snapshot_to_ops_hub(main_url, main_service_key, ext)
        return ext

    if main_url and main_key:
        cargo = _try_call_rpc(main_url, main_key, "get_port_cargo_summary", schema="ops_hub")
        if isinstance(cargo, list) and cargo: ext["portCargoStats"] = cargo
        calls = _try_call_rpc(main_url, main_key, "get_vessel_calls_summary", schema="ops_hub")
        if isinstance(calls, list) and calls: ext["vesselCallsByPort"] = calls
        corr_atk = _try_call_rpc(main_url, main_key, "get_corridor_and_attacks_summary", schema="ops_hub")
        if isinstance(corr_atk, dict):
            if isinstance(corr_atk.get("corridor_by_port"), list) and corr_atk["corridor_by_port"]:
                ext["corridorStats"] = sanitize_corridor_stats(corr_atk["corridor_by_port"])
            if corr_atk.get("attacks_latest") is not None: ext["attacksLatest"] = corr_atk["attacks_latest"]
            if isinstance(corr_atk.get("attacks_recent"), list) and corr_atk["attacks_recent"]: ext["attacksRecent"] = corr_atk["attacks_recent"]

    ext["dataportMeta"] = _derive_dataport_meta(ext)
    return ext



def _apply_ops_mprs_if_newer(
    payload: dict[str, Any],
    mprs_rows: list[dict[str, Any]],
    reports_rows: list[dict[str, Any]],
) -> None:
    if not mprs_rows:
        return
    reports_by_id = {r.get("id"): r for r in (reports_rows or []) if isinstance(r, dict) and r.get("id") is not None}

    by_rep: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for row in mprs_rows:
        if isinstance(row, dict) and row.get("report_id") is not None:
            by_rep[row["report_id"]].append(row)
    if not by_rep:
        return

    def _rep_sort_key(rid: Any) -> tuple[str, str, int]:
        rep = reports_by_id.get(rid) or {}
        dt = str(rep.get("report_date") or rep.get("period_date") or rep.get("created_at") or "")[:19]
        tm = str(rep.get("report_time") or "")
        return (dt, tm, int(rid) if str(rid).isdigit() else 0)

    latest_rid = max(by_rep.keys(), key=_rep_sort_key)
    rep = reports_by_id.get(latest_rid) or {}
    rows = sorted(by_rep[latest_rid], key=lambda x: int(x.get("indicator_order") or 0))

    rdate_raw = str(rep.get("report_date") or rep.get("period_date") or rep.get("created_at") or "")[:10]
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", rdate_raw)
    ua_date = f"{m_iso.group(3)}.{m_iso.group(2)}.{m_iso.group(1)}" if m_iso else (rdate_raw or _current_kyiv_date())
    rtime = str(rep.get("report_time") or "08:00")[:5]

    sar = dict(payload.get("sar") or {})
    if rep.get("units_on_duty") is not None:
        sar["unitsOnDuty"] = int(rep["units_on_duty"])
    if rep.get("units_total") is not None:
        sar["unitsTotal"] = max(1, int(rep["units_total"]))

    extras: list[dict[str, Any]] = []
    for row in rows:
        code = str(row.get("indicator_code") or "").lower().strip()
        name = str(row.get("indicator_name") or "").lower()
        order = int(row.get("indicator_order") or 0)
        d_val = int(row.get("daily_count") or 0)
        y_val = int(row.get("ytd_count") or 0)

        if code in ("distress_signals", "distress") or (not code and order == 1) or re.search(r"(сигнал.*лих|distress)", name):
            sar["distress24h"], sar["distressYtd"] = d_val, y_val
        elif code in ("sar_operations", "sar_ops", "operations") or (not code and order == 2) or re.search(r"пошуково-рятувальн.*операц", name):
            sar["ops24h"], sar["opsYtd"] = d_val, y_val
        elif code in ("rescued_people", "people_rescued", "rescued", "persons_rescued") or (not code and order == 3) or (re.search(r"(врятов|надано допомогу.*осіб)", name) and "mas" not in name):
            sar["rescued24h"], sar["rescuedYtd"] = d_val, y_val
        elif code in ("war_zone_escort", "escort", "vessel_escort") or (not code and order == 7) or re.search(r"(супров|ескорт|переходу суден через зону)", name):
            sar["escort24h"], sar["escortYtd"] = d_val, y_val
        elif code in ("safety_calls", "safety") or (not code and order == 10) or re.search(r"(«safety»|категорії.*безпека)", name):
            sar["safety24h"], sar["safetyYtd"] = d_val, y_val
        else:
            extras.append({"name": row.get("indicator_name"), "daily": d_val, "ytd": y_val})

    payload["sar"] = sar
    payload["sarExtras"] = extras
    payload["reference_date"] = ua_date
    ev_time = f"{ua_date[:5]} {rtime}"
    summary = str(rep.get("summary_notes") or rep.get("summary") or f"Звіт КП «МПРС» ({ua_date} {rtime})")
    for key, d_k, y_k in (
        ("distress", "distress24h", "distressYtd"),
        ("operations", "ops24h", "opsYtd"),
        ("rescued", "rescued24h", "rescuedYtd"),
        ("escort", "escort24h", "escortYtd"),
        ("safety", "safety24h", "safetyYtd"),
    ):
        blk = (payload.get("sarKpiDetails") or {}).get(key)
        if blk is not None:
            ev = {
                "time": ev_time,
                "vessel": f"Звіт КП «МПРС» ({ua_date} {rtime})",
                "channel": "Ops-Reporting / ДМРКЦ",
                "action": f"За добу: {sar.get(d_k, 0)}, з поч. року: {sar.get(y_k, 0)}. {summary}",
                "status": "Опрацьовано",
            }
            blk["events"] = [ev] + [x for x in (blk.get("events") or []) if x.get("time") != ev_time]


def build_payload_from_supabase(
    supabase_url: str, api_key: str, service_key: str, fallback: dict[str, Any]
) -> dict[str, Any]:
    metrics_rows = _fetch_table(supabase_url, api_key, "sar_metrics", "id.desc")
    if not metrics_rows:
        raise RuntimeError("Table sar_metrics returned no rows.")
    m = metrics_rows[0]

    op_ports = _dedupe_by(
        [{"id": r["id"], "name": r["name"], "locode": r["locode"], "statusType": r["status_type"], "statusLabel": r["status_label"], "format": r["format_work"], "berthsActive": r["berths_active"], "draftMax": r["draft_max"], "note": r["note"]} for r in _fetch_table(supabase_url, api_key, "operating_ports", "sort_order.asc")],
        lambda p: str(p.get("id") or p.get("locode") or p.get("name") or ""),
    )
    ch_rows = _dedupe_by(
        [{"id": r["id"], "name": r["name"], "shortDesc": r["short_desc"], "statusType": r["status_type"], "statusLabel": r["status_label"], "maxDraft": r["max_draft"], "mode": r["mode"], "details": r["details"]} for r in _fetch_table(supabase_url, api_key, "channels_status", "sort_order.asc")],
        lambda c: str(c.get("id") or c.get("name") or ""),
    )
    ports_reg = _dedupe_by(
        [{"name": r["name"], "locode": r["locode"], "basin": r["basin"], "status": r["status"], "statusLabel": r["status_label"], "facilities": int(r["facilities_count"]), "note": r["note"]} for r in _fetch_table(supabase_url, api_key, "seaports", "sort_order.asc")],
        lambda p: str(p.get("locode") or p.get("name") or ""),
    )
    fac_rows = _dedupe_by(
        [{"id": r["id"], "name": r["name"], "port": r["port_name"], "status": r["status"], "statusLabel": r["status_label"], "secLevel": r["security_level"], "actCode": r["act_code"], "actValid": bool(r["act_valid"]), "planStatus": r["plan_status"], "planLabel": r["plan_label"]} for r in _fetch_table(supabase_url, api_key, "port_facilities", "sort_order.asc")],
        lambda f: str(f.get("id") or f"{f.get('port', '')}|{f.get('name', '')}"),
    )
    units_rows = _dedupe_by(
        [{"unit": r["unit_name"], "base": r["base_name"], "status": r["status"], "readiness": r["readiness"]} for r in _fetch_table(supabase_url, api_key, "sar_units", "sort_order.asc")],
        lambda u: f"{u.get('unit', '')}|{u.get('base', '')}",
    )

    kpi_details: dict[str, Any] = {
        key: {"title": base_block.get("title", key), "events": []}
        for key, base_block in (fallback.get("sarKpiDetails") or {}).items()
    }
    raw_events = _fetch_table(supabase_url, api_key, "sar_kpi_events", "id.desc")
    for r in raw_events:
        k = r["kpi_key"]
        if k not in kpi_details:
            kpi_details[k] = {"title": r.get("kpi_title", k), "events": []}
        elif r.get("kpi_title"):
            kpi_details[k]["title"] = r["kpi_title"]
        kpi_details[k]["events"].append({
            "time": r["event_time"], "vessel": r["vessel"],
            "channel": r["channel"], "action": r["action_text"], "status": r["status_label"],
        })
    for block in kpi_details.values():
        deduped = _dedupe_by(block["events"], lambda ev: f"{ev.get('time', '')}|{ev.get('vessel', '')}|{ev.get('action', '')}")
        deduped.sort(key=lambda ev: _parse_event_sort_key(ev.get("time", "")), reverse=True)
        block["events"] = deduped

    vessels_rows = [
        {"category": r["category"], "total": int(r["total_vessels"]), "issc": int(r["issc_issued"]), "flag": r.get("flag_state", "Україна"), "note": r["note"]}
        for r in _fetch_table(supabase_url, api_key, "vessel_breakdown", "sort_order.asc")
    ]
    vessels_summary, final_vessels_rows = _build_vessels_summary_and_breakdown(
        supabase_url, api_key, vessels_rows, fallback.get("vesselsSummary") or {}, fallback.get("vesselBreakdown") or [],
    )

    ext_data = _collect_extended_integrations(supabase_url, api_key, service_key, fallback)
    mprs_ops = _try_fetch_optional_table(supabase_url, api_key, "v_mprs_indicators", "", schema="ops_hub")
    if mprs_ops:
        ext_data["opsMprsIndicators"] = mprs_ops
    op_reps = _try_fetch_optional_table(supabase_url, api_key, "v_operational_reports", "", schema="ops_hub")
    if op_reps:
        slim_reps = sorted(
            ({k: v for k, v in r.items() if k != "raw_payload"} for r in op_reps if isinstance(r, dict)),
            key=lambda x: (str(x.get("report_date") or ""), str(x.get("report_time") or ""), int(x.get("id") or 0)),
            reverse=True,
        )[:15]
        keep_ids = {r.get("id") for r in slim_reps}
        ext_data["opsOperationalReports"] = slim_reps
        if ext_data.get("opsMprsIndicators"):
            ext_data["opsMprsIndicators"] = [x for x in ext_data["opsMprsIndicators"] if x.get("report_id") in keep_ids]
    nl_needs = _try_fetch_optional_table(supabase_url, api_key, "nl_needs", "id.desc", schema="public")
    if nl_needs is not None:
        open_n = [x for x in nl_needs if str(x.get("status") or "").lower() not in ("closed", "completed", "done", "виконано", "закрито")]
        ext_data["needsSummary"] = {"total": len(nl_needs), "open": len(open_n), "closed": len(nl_needs) - len(open_n)}

    payload: dict[str, Any] = {
        "query_date": _current_kyiv_date(),
        "reference_date": str(m.get("reference_date") or _current_kyiv_date()),
        "synced_at": _current_kyiv_timestamp(),
        "ministry": m.get("ministry") or fallback["ministry"],
        "department": m.get("department") or fallback["department"],
        "sar": {
            "distress24h": int(m["distress_24h"]), "distressYtd": int(m["distress_ytd"]),
            "ops24h": int(m["ops_24h"]), "opsYtd": int(m["ops_ytd"]),
            "rescued24h": int(m["rescued_24h"]), "rescuedYtd": int(m["rescued_ytd"]),
            "escort24h": int(m["escort_24h"]), "escortYtd": int(m["escort_ytd"]),
            "safety24h": int(m["safety_24h"]), "safetyYtd": int(m["safety_ytd"]),
            "unitsOnDuty": int(m["units_on_duty"]), "unitsTotal": int(m["units_total"]),
        },
        "vesselsSummary": vessels_summary,
        "operatingPorts": op_ports or fallback["operatingPorts"],
        "channels": ch_rows or fallback["channels"],
        "allPortsRegistry": ports_reg or fallback["allPortsRegistry"],
        "portFacilities": fac_rows or fallback["portFacilities"],
        "sarUnits": units_rows or fallback["sarUnits"],
        "sarKpiDetails": kpi_details,
        "vesselBreakdown": final_vessels_rows,
    }
    payload.update(ext_data)
    _apply_ops_mprs_if_newer(payload, ext_data.get("opsMprsIndicators") or [], ext_data.get("opsOperationalReports") or [])
    return payload


def sync_data(json_path: Path) -> tuple[dict[str, Any], str]:
    previous = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else _default_fallback_payload()

    supabase_url = (
        os.environ.get("SUPABASE_URL", "").strip()
        or os.environ.get("NEXT_PUBLIC_SUPABASE_URL", "").strip()
        or DEFAULT_MAIN_SUPABASE_URL
    )
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    anon_key = (
        os.environ.get("SUPABASE_ANON_KEY", "").strip()
        or os.environ.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", "").strip()
        or DEFAULT_MAIN_ANON_KEY
    )
    supabase_key = service_key or anon_key

    try:
        payload = build_payload_from_supabase(supabase_url, supabase_key, service_key, previous)
        source_mode = "supabase"
    except (URLError, RuntimeError, KeyError, TypeError, ValueError) as exc:
        print(f"[WARN] Main Supabase sync fallback: {exc}")
        payload = dict(previous)
        payload["query_date"] = _current_kyiv_date()
        payload["synced_at"] = _current_kyiv_timestamp()
        payload.update(_collect_extended_integrations(supabase_url, supabase_key, service_key, previous))
        source_mode = "local-fallback"

    errors = validate_dashboard_payload(payload)
    if errors:
        raise ValueError("Dashboard payload validation failed: " + "; ".join(errors))

    old_clean = {k: v for k, v in previous.items() if k != "_merkle"}
    new_clean = {k: v for k, v in payload.items() if k != "_merkle"}
    base_hash = (previous.get("_merkle") or {}).get("root") or _sha256_canonical(old_clean)
    merkle = compute_merkle_tree(new_clean)
    payload["_merkle"] = merkle

    patch_doc = {
        "baseHash": base_hash,
        "targetHash": merkle["root"],
        "generatedAt": payload["synced_at"],
        "ops": build_rfc6902_patch(old_clean, new_clean),
    }

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json_path.with_suffix(".msgpack").write_bytes(encode_msgpack(payload))
    (json_path.parent / "dashboard-patch.json").write_text(json.dumps(patch_doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return payload, source_mode


if __name__ == "__main__":
    root_dir = _resolve_root_dir()
    base = root_dir / "dashboard-data.json"
    data, mode = sync_data(base)
    vdm = (data.get("vesselDamageMonitor") or {}).get("summary") or {}
    print(f"OK ({mode}): vdmIncidents={vdm.get('totalIncidents', 0)}, json={base.stat().st_size}B, msgpack={base.with_suffix('.msgpack').stat().st_size}B")