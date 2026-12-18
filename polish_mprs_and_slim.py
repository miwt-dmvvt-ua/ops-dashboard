# polish_mprs_and_slim.py
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

CLEAN_MPRS_PY = r'''def _apply_ops_mprs_if_newer(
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


'''


def main() -> None:
    root = Path(__file__).resolve().parent

    # 1. Оновлюємо scripts/sync_script.py (точні indicator_code + обрізка raw_payload)
    sync_p = root / "scripts" / "sync_script.py"
    src = sync_p.read_text(encoding="utf-8")

    s = src.find("def _apply_ops_mprs_if_newer(")
    e = src.find("def build_payload_from_supabase(")
    assert s != -1 and e != -1
    src = src[:s] + CLEAN_MPRS_PY + src[e:]

    old_trim = '    op_reps = _try_fetch_optional_table(supabase_url, api_key, "v_operational_reports", "", schema="ops_hub")\n    if op_reps:\n        ext_data["opsOperationalReports"] = op_reps'
    new_trim = '''    op_reps = _try_fetch_optional_table(supabase_url, api_key, "v_operational_reports", "", schema="ops_hub")
    if op_reps:
        slim_reps = sorted(
            ({k: v for k, v in r.items() if k != "raw_payload"} for r in op_reps if isinstance(r, dict)),
            key=lambda x: (str(x.get("report_date") or ""), str(x.get("report_time") or ""), int(x.get("id") or 0)),
            reverse=True,
        )[:15]
        keep_ids = {r.get("id") for r in slim_reps}
        ext_data["opsOperationalReports"] = slim_reps
        if ext_data.get("opsMprsIndicators"):
            ext_data["opsMprsIndicators"] = [x for x in ext_data["opsMprsIndicators"] if x.get("report_id") in keep_ids]'''
    if old_trim in src:
        src = src.replace(old_trim, new_trim, 1)

    sync_p.write_text(src, encoding="utf-8")
    print("OK: оновлено scripts/sync_script.py")

    # 2. Оновлюємо index.html (точні indicator_code + легкий select без raw_payload)
    idx_p = root / "index.html"
    idx = idx_p.read_text(encoding="utf-8")

    idx = idx.replace(
        "fetchSupabase(SUPABASE_CONFIG, 'v_operational_reports?select=*', 'ops_hub')",
        "fetchSupabase(SUPABASE_CONFIG, 'v_operational_reports?select=id,enterprise_id,report_type,report_date,report_time,title,dispatcher_name,units_on_duty,units_total,summary_notes,created_at&order=report_date.desc&limit=20', 'ops_hub')",
    )

    old_js_mprs = """    function applyOpsMprsIfNewer() {
      var mprsRows = state.opsMprsIndicators, repRows = state.opsOperationalReports;
      if (!Array.isArray(mprsRows) || !mprsRows.length) return;
      var byId = Object.create(null);
      (repRows || []).forEach(function (r) { if (r && r.id != null) byId[r.id] = r; });
      var byRep = Object.create(null);
      mprsRows.forEach(function (row) { if (row && row.report_id != null) (byRep[row.report_id] = byRep[row.report_id] || []).push(row); });
      var rids = Object.keys(byRep); if (!rids.length) return;
      rids.sort(function (a, b) {
        var ra = byId[a] || {}, rb = byId[b] || {};
        var da = String(ra.report_date || ra.period_date || ra.created_at || ''), db = String(rb.report_date || rb.period_date || rb.created_at || '');
        return db.localeCompare(da);
      });
      var latestId = rids[0], rep = byId[latestId] || {}, rows = byRep[latestId];
      var rdate = String(rep.report_date || rep.period_date || rep.created_at || '').slice(0, 10);
      var uaDate = rdate ? fmtUaDate(rdate) : formatDateNow(), rtime = String(rep.report_time || '08:00').slice(0, 5);
      var sar = Object.assign({}, state.sar);
      rows.forEach(function (row) {
        var txt = (String(row.indicator_code || '') + ' ' + String(row.indicator_name || '')).toLowerCase();
        var dVal = Number(row.daily_count) || 0, yVal = Number(row.ytd_count) || 0;
        if (/(лих|distress)/.test(txt)) { sar.distress24h = dVal; sar.distressYtd = yVal; }
        else if (/(операц|ops|рятувальн.*опер)/.test(txt)) { sar.ops24h = dVal; sar.opsYtd = yVal; }
        else if (/(врятов|допомог|rescued)/.test(txt)) { sar.rescued24h = dVal; sar.rescuedYtd = yVal; }
        else if (/(супров|ескорт|escort)/.test(txt)) { sar.escort24h = dVal; sar.escortYtd = yVal; }
        else if (/(safety|безпек)/.test(txt)) { sar.safety24h = dVal; sar.safetyYtd = yVal; }
        else if (/(готовн|чергуван|одиниц|unit)/.test(txt)) { if (dVal > 0) sar.unitsOnDuty = dVal; if (yVal > 0) sar.unitsTotal = Math.max(dVal, yVal); }
      });
      state.sar = sar; state.reportDate = uaDate;
      var evTime = uaDate.slice(0, 5) + ' ' + rtime;
      var sumTxt = String(rep.summary || rep.notes || ('Звіт КП «МПРС» з Ops-Reporting станом на ' + uaDate + ' ' + rtime));
      [['distress','distress24h','distressYtd'],['operations','ops24h','opsYtd'],['rescued','rescued24h','rescuedYtd'],['escort','escort24h','escortYtd'],['safety','safety24h','safetyYtd']]
        .forEach(function (t) {
          var blk = state.sarKpiDetails[t[0]]; if (!blk) return;
          var ev = { time: evTime, vessel: 'Звіт КП «МПРС» (' + uaDate + ' ' + rtime + ')', channel: 'Ops-Reporting / ДМРКЦ', action: sumTxt + ' (за добу: ' + sar[t[1]] + ', з поч. року: ' + sar[t[2]] + ')', status: 'Опрацьовано' };
          blk.events = [ev].concat((blk.events || []).filter(function (x) { return x.time !== evTime; }));
        });
    }"""

    new_js_mprs = """    function applyOpsMprsIfNewer() {
      var mprsRows = state.opsMprsIndicators, repRows = state.opsOperationalReports;
      if (!Array.isArray(mprsRows) || !mprsRows.length) return;
      var byId = Object.create(null);
      (repRows || []).forEach(function (r) { if (r && r.id != null) byId[r.id] = r; });
      var byRep = Object.create(null);
      mprsRows.forEach(function (row) { if (row && row.report_id != null) (byRep[row.report_id] = byRep[row.report_id] || []).push(row); });
      var rids = Object.keys(byRep); if (!rids.length) return;
      rids.sort(function (a, b) {
        var ra = byId[a] || {}, rb = byId[b] || {};
        var ka = String(ra.report_date || '') + ' ' + String(ra.report_time || ''), kb = String(rb.report_date || '') + ' ' + String(rb.report_time || '');
        return kb !== ka ? kb.localeCompare(ka) : ((+b || 0) - (+a || 0));
      });
      var latestId = rids[0], rep = byId[latestId] || {}, rows = byRep[latestId];
      var rdate = String(rep.report_date || rep.created_at || '').slice(0, 10);
      var uaDate = rdate ? fmtUaDate(rdate) : formatDateNow(), rtime = String(rep.report_time || '08:00').slice(0, 5);
      var sar = Object.assign({}, state.sar);
      if (rep.units_on_duty != null) sar.unitsOnDuty = +rep.units_on_duty;
      if (rep.units_total != null) sar.unitsTotal = Math.max(1, +rep.units_total);
      rows.forEach(function (row) {
        var code = String(row.indicator_code || '').toLowerCase().trim(), name = String(row.indicator_name || '').toLowerCase(), ord = +row.indicator_order || 0;
        var dVal = +row.daily_count || 0, yVal = +row.ytd_count || 0;
        if (code === 'distress_signals' || code === 'distress' || (!code && ord === 1) || /(сигнал.*лих|distress)/.test(name)) { sar.distress24h = dVal; sar.distressYtd = yVal; }
        else if (code === 'sar_operations' || code === 'sar_ops' || (!code && ord === 2) || /пошуково-рятувальн.*операц/.test(name)) { sar.ops24h = dVal; sar.opsYtd = yVal; }
        else if (code === 'rescued_people' || code === 'people_rescued' || code === 'rescued' || (!code && ord === 3) || (/(врятов|надано допомогу.*осіб)/.test(name) && name.indexOf('mas') === -1)) { sar.rescued24h = dVal; sar.rescuedYtd = yVal; }
        else if (code === 'war_zone_escort' || code === 'escort' || (!code && ord === 7) || /(супров|ескорт|переходу суден через зону)/.test(name)) { sar.escort24h = dVal; sar.escortYtd = yVal; }
        else if (code === 'safety_calls' || code === 'safety' || (!code && ord === 10) || /(«safety»|категорії.*безпека)/.test(name)) { sar.safety24h = dVal; sar.safetyYtd = yVal; }
      });
      state.sar = sar; state.reportDate = uaDate;
      var evTime = uaDate.slice(0, 5) + ' ' + rtime;
      var sumTxt = String(rep.summary_notes || rep.summary || ('Звіт КП «МПРС» (' + uaDate + ' ' + rtime + ')'));
      [['distress','distress24h','distressYtd'],['operations','ops24h','opsYtd'],['rescued','rescued24h','rescuedYtd'],['escort','escort24h','escortYtd'],['safety','safety24h','safetyYtd']]
        .forEach(function (t) {
          var blk = state.sarKpiDetails[t[0]]; if (!blk) return;
          var ev = { time: evTime, vessel: 'Звіт КП «МПРС» (' + uaDate + ' ' + rtime + ')', channel: 'Ops-Reporting / ДМРКЦ', action: 'За добу: ' + sar[t[1]] + ', з поч. року: ' + sar[t[2]] + '. ' + sumTxt, status: 'Опрацьовано' };
          blk.events = [ev].concat((blk.events || []).filter(function (x) { return x.time !== evTime; }));
        });
    }"""

    assert old_js_mprs in idx, "Не знайдено applyOpsMprsIfNewer у index.html"
    idx = idx.replace(old_js_mprs, new_js_mprs, 1)
    idx_p.write_text(idx, encoding="utf-8")
    print("OK: оновлено index.html")

    subprocess.run([sys.executable, str(root / "scripts" / "sync_script.py")], check=True)
    dj = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))
    print("Підсумок SAR (18.12):", json.dumps(dj.get("sar"), ensure_ascii=False))
    print("Розмір JSON:", (root / "dashboard-data.json").stat().st_size, "B | MsgPack:", (root / "dashboard-data.msgpack").stat().st_size, "B")


if __name__ == "__main__":
    main()