# fix_ops_mprs_eav.py
from __future__ import annotations

from pathlib import Path

EAV_HELPER = r'''def _apply_ops_mprs_if_newer(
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

    def _rep_sort_key(rid: Any) -> tuple[str, str]:
        rep = reports_by_id.get(rid) or {}
        dt = str(rep.get("report_date") or rep.get("period_date") or rep.get("created_at") or "")[:19]
        tm = str(rep.get("report_time") or "")
        return (dt, tm)

    latest_rid = max(by_rep.keys(), key=_rep_sort_key)
    rep = reports_by_id.get(latest_rid) or {}
    rows = sorted(by_rep[latest_rid], key=lambda x: int(x.get("indicator_order") or 0))

    rdate_raw = str(rep.get("report_date") or rep.get("period_date") or rep.get("created_at") or "")[:10]
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", rdate_raw)
    ua_date = f"{m_iso.group(3)}.{m_iso.group(2)}.{m_iso.group(1)}" if m_iso else (rdate_raw or _current_kyiv_date())
    rtime = str(rep.get("report_time") or "08:00")[:5]

    sar = dict(payload.get("sar") or {})
    for row in rows:
        code = str(row.get("indicator_code") or "").lower()
        name = str(row.get("indicator_name") or "").lower()
        txt = f"{code} {name}"
        d_val = int(row.get("daily_count") or 0)
        y_val = int(row.get("ytd_count") or 0)
        if re.search(r"(лих|distress)", txt):
            sar["distress24h"], sar["distressYtd"] = d_val, y_val
        elif re.search(r"(операц|ops|рятувальн.*опер)", txt):
            sar["ops24h"], sar["opsYtd"] = d_val, y_val
        elif re.search(r"(врятов|допомог|rescued)", txt):
            sar["rescued24h"], sar["rescuedYtd"] = d_val, y_val
        elif re.search(r"(супров|ескорт|escort)", txt):
            sar["escort24h"], sar["escortYtd"] = d_val, y_val
        elif re.search(r"(safety|безпек)", txt):
            sar["safety24h"], sar["safetyYtd"] = d_val, y_val
        elif re.search(r"(готовн|чергуван|одиниц|unit)", txt):
            if d_val > 0:
                sar["unitsOnDuty"] = d_val
            if y_val > 0:
                sar["unitsTotal"] = max(d_val, y_val)

    payload["sar"] = sar
    payload["reference_date"] = ua_date
    ev_time = f"{ua_date[:5]} {rtime}"
    summary = str(rep.get("summary") or rep.get("notes") or f"Звіт КП «МПРС» з Ops-Reporting станом на {ua_date} {rtime}")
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
                "action": f"{summary} (за добу: {sar.get(d_k, 0)}, з поч. року: {sar.get(y_k, 0)})",
                "status": "Опрацьовано",
            }
            blk["events"] = [ev] + [x for x in (blk.get("events") or []) if x.get("time") != ev_time]


'''


def main() -> None:
    p = Path(__file__).resolve().parent / "scripts" / "sync_script.py"
    src = p.read_text(encoding="utf-8")

    # 1. Зчитуємо без order=id.desc (бо в mprs_indicators немає id) + тягнемо v_operational_reports
    src = src.replace(
        '    mprs_ops = _try_fetch_optional_table(supabase_url, api_key, "v_mprs_indicators", "id.desc", schema="ops_hub")\n'
        '    if mprs_ops:\n'
        '        ext_data["opsMprsIndicators"] = mprs_ops[:5]',
        '    mprs_ops = _try_fetch_optional_table(supabase_url, api_key, "v_mprs_indicators", "", schema="ops_hub")\n'
        '    if mprs_ops:\n'
        '        ext_data["opsMprsIndicators"] = mprs_ops\n'
        '    op_reps = _try_fetch_optional_table(supabase_url, api_key, "v_operational_reports", "", schema="ops_hub")\n'
        '    if op_reps:\n'
        '        ext_data["opsOperationalReports"] = op_reps',
    )

    # 2. Замінюємо _apply_ops_mprs_if_newer на EAV-версію
    s = src.find("def _apply_ops_mprs_if_newer(")
    e = src.find("def build_payload_from_supabase(")
    assert s != -1 and e != -1
    src = src[:s] + EAV_HELPER + src[e:]

    src = src.replace(
        '_apply_ops_mprs_if_newer(payload, ext_data.get("opsMprsIndicators") or [])',
        '_apply_ops_mprs_if_newer(payload, ext_data.get("opsMprsIndicators") or [], ext_data.get("opsOperationalReports") or [])',
    )

    p.write_text(src, encoding="utf-8")
    print("OK: scripts/sync_script.py оновлено під структуру ops_reporting.mprs_indicators.")


if __name__ == "__main__":
    main()