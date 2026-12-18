# wire_vdm_exact.py
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

MAIN_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
MAIN_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def get_json(url: str, key: str) -> list:
    h = {"apikey": key, "Accept": "application/json"}
    if key.count(".") == 2:
        h["Authorization"] = f"Bearer {key}"
    with urlopen(Request(url, headers=h), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_vdm_key(root: Path) -> str:
    idx = root / "index.html"
    if idx.exists():
        m = re.search(r"vdmKey:\s*'([^']+)'", idx.read_text(encoding="utf-8"))
        if m and m.group(1):
            return m.group(1)
    return os.environ.get("VDM_SUPABASE_ANON_KEY", "").strip() or MAIN_KEY


def inspect_sources(vdm_key: str) -> None:
    print("1) Перевіряємо повну структуру public.vessel_incidents ...")
    rows = get_json(f"{VDM_URL}/rest/v1/vessel_incidents?select=*&limit=2", vdm_key)
    if rows and isinstance(rows[0], dict):
        print(f"   Усі колонки ({len(rows[0])}): {list(rows[0].keys())}")
        sample_preview = {k: (str(v)[:60] if v is not None else None) for k, v in rows[0].items()}
        print(f"   Зразок 1-го рядка: {json.dumps(sample_preview, ensure_ascii=False)}")

    print("\n2) Перевіряємо всі унікальні дати в sar_kpi_events (головний Supabase) ...")
    ev_rows = get_json(f"{MAIN_URL}/rest/v1/sar_kpi_events?select=id,event_time,kpi_key&order=id.desc&limit=50", MAIN_KEY)
    times = sorted({str(r.get("event_time") or "") for r in ev_rows}, reverse=True)
    print(f"   Унікальні дати в sar_kpi_events (усього рядків={len(ev_rows)}): {times}")


def patch_sync_script(root: Path, vdm_key: str) -> None:
    p = root / "scripts" / "sync_script.py"
    src = p.read_text(encoding="utf-8")

    # Гарантуємо вшиті дефолти для VDM
    src = re.sub(r'DEFAULT_VDM_URL\s*=\s*"[^"]*"', f'DEFAULT_VDM_URL = "{VDM_URL}"', src)
    src = re.sub(r'DEFAULT_VDM_KEY\s*=\s*"[^"]*"', f'DEFAULT_VDM_KEY = "{vdm_key}"', src)
    src = re.sub(r'DEFAULT_VDM_TABLE\s*=\s*"[^"]*"', 'DEFAULT_VDM_TABLE = "vessel_incidents"', src)

    # Оновлюємо перевірку колонок та нормалізацію під vessel_incidents (*_raw + структуровані поля)
    old_check = 'if sample_keys & {"vessel_name", "ship_name", "vessel", "imo", "incident_date", "attack_date"} or tbl == vdm_table:'
    new_check = 'if sample_keys & {"vessel_name", "ship_name", "vessel", "vessel_raw", "imo", "incident_date", "attack_date", "location_raw"} or tbl == vdm_table:'
    if old_check in src:
        src = src.replace(old_check, new_check, 1)

    new_norm = '''def _normalize_vdm_rows(raw_rows: list[dict[str, Any]]) -> dict[str, Any]:
    incidents: list[dict[str, Any]] = []
    unique_vessels: set[str] = set()
    status_counts: dict[str, int] = defaultdict(int)
    year_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"commercial": 0, "other": 0, "total": 0})
    port_counts: dict[str, int] = defaultdict(int)
    weapon_counts: dict[str, int] = defaultdict(int)

    commercial_total = commercial_departed = sunk_grounded = very_serious = repeat_hits = killed = wounded = missing = danube_count = 0

    for idx, r in enumerate(raw_rows):
        if not isinstance(r, dict):
            continue
        vraw = str(r.get("vessel_raw") or "").strip()
        lraw = str(r.get("location_raw") or "").strip()
        draw = str(r.get("damage_raw") or "").strip()
        craw = str(r.get("casualties_raw") or "").strip()
        mraw = str(r.get("measures_raw") or "").strip()

        vessel = str(r.get("vessel_name") or r.get("ship_name") or r.get("name") or r.get("vessel") or "").strip()
        if not vessel and vraw:
            vessel = re.split(r"[\\(\\n;]", vraw)[0].strip()
        if not vessel:
            vessel = f"Судно #{idx + 1}"

        imo = str(r.get("imo") or r.get("imo_number") or "").strip()
        if not imo and vraw:
            m_imo = re.search(r"IMO\\s*[:#]?\\s*(\\d{7})", vraw, re.I)
            if m_imo:
                imo = m_imo.group(1)

        flag = str(r.get("flag") or r.get("flag_state") or "").strip()
        if not flag and vraw:
            m_fl = re.search(r"(?:прапор|flag)[:\\s]+([^,;\\n\\)]+)", vraw, re.I)
            flag = m_fl.group(1).strip() if m_fl else "—"
        flag = flag or "—"

        date_raw = str(r.get("incident_date") or r.get("attack_date") or r.get("damage_date") or r.get("date") or r.get("event_date") or "")[:10]
        if not date_raw:
            for txt in (lraw, draw, vraw):
                m_dt = re.search(r"(\\d{2})\\.(\\d{2})\\.(\\d{4})", txt)
                if m_dt:
                    date_raw = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
                    break
        year = str(r.get("year") or (date_raw[:4] if re.match(r"^\\d{4}", date_raw) else "Інше")).strip()
        if not date_raw and re.match(r"^\\d{4}$", year):
            date_raw = f"{year}-01-01"

        port = str(r.get("port") or r.get("port_or_area") or r.get("location") or r.get("aquatory") or "").strip()
        if not port and lraw:
            port = re.split(r"[,\\n;]", lraw)[0].strip()
        port = port or "Не вказано"

        region = str(r.get("region") or r.get("cluster") or _classify_cluster(port + " " + lraw)).strip()
        fleet_type = str(r.get("fleet_type") or r.get("vessel_category") or r.get("fleet") or "").strip()
        if not fleet_type:
            if re.search(r"(тф|торгов|балкер|танкер|суховантаж|контейнер|cargo|imo\\s*\\d{7})", (vraw + " " + str(r.get("cargo_raw") or "")).lower()):
                fleet_type = "ТФ"
            else:
                fleet_type = "Інші / ДФ / ГТС"

        status = str(r.get("current_status") or r.get("vessel_status") or r.get("status") or "").strip()
        if not status:
            low_dm = (draw + " " + mraw).lower()
            if re.search(r"(затонул|піш\\w*\\s*на\\s*дно|ґрунт|грунт|sunk|grounded)", low_dm):
                status = "Затонуло / На ґрунті"
            elif re.search(r"(захопл|невідом)", low_dm):
                status = "Захоплено / Невідомо"
            elif re.search(r"(вийшл|рейс|експлуатац)", low_dm):
                status = "Вийшло з порту / В експлуатації"
            elif re.search(r"(аварійн|без\\s*ходу)", low_dm):
                status = "Аварійний стан / Без ходу"
            else:
                status = "На плаву (в порту / відстій)"

        severity = str(r.get("imo_severity") or r.get("severity") or "").strip()
        weapon = str(r.get("weapon") or r.get("weapon_type") or r.get("cause") or "").strip()
        if not weapon and draw:
            low_d = draw.lower()
            if "бпла" in low_d or "дрон" in low_d or "шахед" in low_d: weapon = "БПЛА"
            elif "ракет" in low_d or "іскандер" in low_d or "оникс" in low_d or "х-" in low_d: weapon = "Ракета"
            elif "мін" in low_d: weapon = "Міна"
            elif "каб" in low_d or "авіа" in low_d: weapon = "Авіаудар / КАБ"
            elif "артил" in low_d or "рсзв" in low_d: weapon = "Артилерія / РСЗВ"
            else: weapon = re.split(r"[,\\n;.]", draw)[0].strip()[:48] or "Невідомо"
        weapon = weapon or "Невідомо"

        def _extract_cas(rx: str, txt: str) -> int:
            m = re.search(rx, txt, re.I)
            return int(m.group(1)) if m else 0

        k = int(r.get("killed") or r.get("dead") or _extract_cas(r"(?:загиб\\w*|вбит\\w*|dead|killed)\\D{0,10}(\\d+)", craw) or _extract_cas(r"(\\d+)\\s*(?:загиб|вбит)", craw))
        w = int(r.get("wounded") or r.get("injured") or _extract_cas(r"(?:поран\\w*|травм\\w*|injured|wounded)\\D{0,10}(\\d+)", craw) or _extract_cas(r"(\\d+)\\s*(?:поран|травм)", craw))
        m = int(r.get("missing") or _extract_cas(r"(?:зник\\w*|missing)\\D{0,10}(\\d+)", craw) or _extract_cas(r"(\\d+)\\s*зник", craw))
        cas = int(r.get("casualties") or (k + w + m))
        if cas == 0 and craw and not re.search(r"(нема|відсутн|без\\s*постр|0)", craw.lower()):
            m_any = re.search(r"(\\d+)", craw)
            if m_any:
                cas = int(m_any.group(1))

        is_repeat = bool(r.get("is_repeat") or r.get("repeat_hit") or False)
        is_comm = bool(re.search(r"(тф|торгов|мерчант|commercial|cargo|балкер|танкер|контейнер)", fleet_type.lower()))
        departed = bool(r.get("departed") or re.search(r"(вийш|рейс|експлуатац)", status.lower()))

        v_key = imo or re.sub(r"[^a-zа-яіїєґ0-9]", "", vessel.lower())
        if v_key in unique_vessels:
            is_repeat = True
        unique_vessels.add(v_key)

        if is_repeat: repeat_hits += 1
        if is_comm:
            commercial_total += 1
            if departed: commercial_departed += 1
            year_counts[year]["commercial"] += 1
        else:
            year_counts[year]["other"] += 1
        year_counts[year]["total"] += 1

        if re.search(r"(затонул|ґрунт|грунт|sunk|grounded)", status.lower()): sunk_grounded += 1
        if re.search(r"(very\\s*serious|дуже\\s*серйоз|загиб|затонул)", (severity + " " + status).lower()) or k > 0: very_serious += 1
        if "дунай" in region.lower() or re.search(r"(ізмаїл|рені|усть-дунайськ|бистре)", (port + " " + lraw).lower()): danube_count += 1

        killed += k; wounded += w; missing += m
        status_counts[status] += 1; port_counts[port] += 1; weapon_counts[weapon] += 1

        incidents.append({
            "id": r.get("id") or r.get("seq") or f"VDM-{idx + 1}",
            "date": date_raw, "year": year, "monthLabel": str(r.get("month_label") or ""),
            "vessel": vessel, "imo": imo, "flag": flag, "fleetType": fleet_type,
            "port": port, "region": region, "status": status, "weapon": weapon,
            "killed": k, "wounded": w, "missing": m, "casualties": cas,
            "isRepeat": is_repeat, "note": draw or mraw,
        })

    incidents.sort(key=lambda x: (x["year"], x["date"], str(x["id"])), reverse=True)
    latest_date = next((i["date"] for i in incidents if i["date"] and not i["date"].endswith("-01-01")), "") or next((i["date"] for i in incidents if i["date"]), "")

    return {
        "source": "VesselDamageMonitor",
        "asOfDate": latest_date,
        "syncedAt": _current_kyiv_timestamp(),
        "summary": {
            "totalIncidents": len(incidents), "uniqueVessels": len(unique_vessels), "repeatHits": repeat_hits,
            "commercialFleet": commercial_total, "commercialDeparted": commercial_departed,
            "sunkOrGrounded": sunk_grounded, "verySeriousImo": very_serious,
            "casualtiesTotal": killed + wounded + missing if (killed + wounded + missing) > 0 else sum(i["casualties"] for i in incidents),
            "killed": killed, "wounded": wounded, "missing": missing, "danubeCluster": danube_count,
        },
        "statusBreakdown": sorted([{"label": k, "count": v} for k, v in status_counts.items()], key=lambda x: x["count"], reverse=True),
        "yearlyDynamics": [{"year": y, **d} for y, d in sorted(year_counts.items())],
        "topPorts": sorted([{"port": k, "count": v} for k, v in port_counts.items()], key=lambda x: x["count"], reverse=True)[:10],
        "weaponsBreakdown": sorted([{"label": k, "count": v} for k, v in weapon_counts.items()], key=lambda x: x["count"], reverse=True)[:8],
        "incidents": incidents,
    }


'''
    s_pos = src.find("def _normalize_vdm_rows(")
    e_pos = src.find("def _score_vdm_candidate(")
    assert s_pos != -1 and e_pos != -1, "Не знайдено _normalize_vdm_rows у sync_script.py"
    src = src[:s_pos] + new_norm + src[e_pos:]
    p.write_text(src, encoding="utf-8")
    print("   Оновлено парсер VDM у scripts/sync_script.py")


def patch_index_html(root: Path, vdm_key: str) -> None:
    p = root / "index.html"
    src = p.read_text(encoding="utf-8")

    # Гарантуємо правильні вшиті реквізити VDM (ogopbpmxpxjzvzktxder.supabase.co + vessel_incidents)
    src = re.sub(r"vdmUrl:\s*'[^']*'", f"vdmUrl: '{VDM_URL}'", src, count=1)
    src = re.sub(r"vdmKey:\s*'[^']*'", f"vdmKey: '{vdm_key}'", src, count=1)
    src = re.sub(r"vdmTable:\s*'[^']*'", "vdmTable: 'vessel_incidents'", src, count=1)

    # У browser loadLiveVdm теж приймаємо vessel_raw / location_raw / casualties_raw + пакуємо їх так само
    src = src.replace(
        "return /^(vessel_name|ship_name|vessel|imo|incident_date|attack_date|damage_date|killed|wounded|casualties|weapon)$/.test(k);",
        "return /^(vessel_name|ship_name|vessel|vessel_raw|imo|incident_date|attack_date|damage_date|location_raw|damage_raw|casualties_raw|killed|wounded|casualties|weapon)$/.test(k);",
    )

    old_map = """        if (raw && Array.isArray(raw)) {
          var uniq = Object.create(null), k = 0, w = 0, m = 0, sg = 0, rep = 0, cf = 0;
          var incs = raw.map(function (r, idx) {
            var ves = String(r.vessel_name || r.ship_name || r.name || r.vessel || ('Судно #' + (idx + 1))).trim();
            var dt = String(r.incident_date || r.attack_date || r.damage_date || r.date || r.event_date || '').slice(0, 10);
            var st = String(r.current_status || r.vessel_status || r.status || 'На плаву');
            var fl = String(r.fleet_type || r.vessel_category || r.fleet || 'ТФ');
            var kk = Number(r.killed || r.dead || 0), ww = Number(r.wounded || r.injured || 0), mm = Number(r.missing || 0);
            var key = String(r.imo || ves).toLowerCase();
            var isRep = Boolean(r.is_repeat || r.repeat_hit || uniq[key]); uniq[key] = 1;
            if (isRep) rep++;
            if (/(затонул|ґрунт|грунт|sunk|grounded)/i.test(st)) sg++;
            if (/(тф|торгов|commercial)/i.test(fl)) cf++;
            k += kk; w += ww; m += mm;
            return {
              id: r.id || ('VDM-' + idx), date: dt, year: dt.slice(0, 4) || 'Інше', vessel: ves,
              imo: r.imo || '', flag: r.flag || r.flag_state || '—', fleetType: fl,
              port: r.port || r.port_or_area || r.location || '—',
              region: r.region || r.cluster || classifyCluster(r.port || ''),
              status: st, weapon: r.weapon || r.weapon_type || r.cause || '—',
              killed: kk, wounded: ww, missing: mm, casualties: Number(r.casualties || (kk + ww + mm)),
              isRepeat: isRep
            };
          }).sort(function (a, b) { return b.date.localeCompare(a.date); });"""

    new_map = """        if (raw && Array.isArray(raw)) {
          var uniq = Object.create(null), k = 0, w = 0, m = 0, sg = 0, rep = 0, cf = 0, totCas = 0;
          var yrMap = Object.create(null), ptMap = Object.create(null);
          function extN(rx, txt) { var mm = String(txt || '').match(rx); return mm ? Number(mm[1]) : 0; }
          var incs = raw.map(function (r, idx) {
            var vraw = String(r.vessel_raw || '').trim(), lraw = String(r.location_raw || '').trim();
            var draw = String(r.damage_raw || '').trim(), craw = String(r.casualties_raw || '').trim(), mraw = String(r.measures_raw || '').trim();
            var ves = String(r.vessel_name || r.ship_name || r.name || r.vessel || (vraw.split(/[\\(\\n;]/)[0]) || ('Судно #' + (idx + 1))).trim();
            var imo = String(r.imo || r.imo_number || ((vraw.match(/IMO\\s*[:#]?\\s*(\\d{7})/i) || [])[1]) || '').trim();
            var dt = String(r.incident_date || r.attack_date || r.damage_date || r.date || r.event_date || '').slice(0, 10);
            if (!dt) {
              var dm = (lraw + ' ' + draw + ' ' + vraw).match(/(\\d{2})\\.(\\d{2})\\.(\\d{4})/);
              if (dm) dt = dm[3] + '-' + dm[2] + '-' + dm[1];
            }
            var yr = String(r.year || (dt.slice(0, 4)) || 'Інше');
            if (!dt && /^\\d{4}$/.test(yr)) dt = yr + '-01-01';
            var pt = String(r.port || r.port_or_area || r.location || (lraw.split(/[,\\n;]/)[0]) || 'Не вказано').trim();
            var reg = String(r.region || r.cluster || classifyCluster(pt + ' ' + lraw)).trim();
            var fl = String(r.fleet_type || r.vessel_category || r.fleet || (/(тф|торгов|балкер|танкер|суховантаж|cargo|imo\\s*\\d{7})/i.test(vraw + ' ' + (r.cargo_raw || '')) ? 'ТФ' : 'Інші')).trim();
            var dmLow = (draw + ' ' + mraw).toLowerCase();
            var st = String(r.current_status || r.vessel_status || r.status || (
              /(затонул|ґрунт|грунт|sunk|grounded)/.test(dmLow) ? 'Затонуло / На ґрунті' :
              /(захопл|невідом)/.test(dmLow) ? 'Захоплено / Невідомо' :
              /(вийшл|рейс|експлуатац)/.test(dmLow) ? 'Вийшло з порту / В експлуатації' : 'На плаву'
            ));
            var wp = String(r.weapon || r.weapon_type || r.cause || (
              /бпла|дрон|шахед/i.test(draw) ? 'БПЛА' : /ракет|іскандер|оникс|х-/i.test(draw) ? 'Ракета' :
              /мін/i.test(draw) ? 'Міна' : /каб|авіа/i.test(draw) ? 'КАБ' : (draw.split(/[,\\n;.]/)[0].slice(0, 40) || '—')
            )).trim();
            var kk = Number(r.killed || r.dead || extN(/(?:загиб\\w*|вбит\\w*|killed)\\D{0,10}(\\d+)/i, craw) || extN(/(\\d+)\\s*(?:загиб|вбит)/i, craw));
            var ww = Number(r.wounded || r.injured || extN(/(?:поран\\w*|травм\\w*|wounded)\\D{0,10}(\\d+)/i, craw) || extN(/(\\d+)\\s*(?:поран|травм)/i, craw));
            var mm = Number(r.missing || extN(/(?:зник\\w*|missing)\\D{0,10}(\\d+)/i, craw) || extN(/(\\d+)\\s*зник/i, craw));
            var cas = Number(r.casualties || (kk + ww + mm)) || ((craw && !/(нема|відсутн|без\\s*постр|\\b0\\b)/i.test(craw)) ? extN(/(\\d+)/, craw) : 0);
            var key = (imo || ves.toLowerCase().replace(/[^a-zа-яіїєґ0-9]/g, ''));
            var isRep = Boolean(r.is_repeat || r.repeat_hit || uniq[key]); uniq[key] = 1;
            if (isRep) rep++;
            if (/(затонул|ґрунт|грунт|sunk|grounded)/i.test(st)) sg++;
            if (/(тф|торгов|commercial)/i.test(fl)) cf++;
            k += kk; w += ww; m += mm; totCas += cas;
            yrMap[yr] = (yrMap[yr] || 0) + 1; ptMap[pt] = (ptMap[pt] || 0) + 1;
            return {
              id: r.id || r.seq || ('VDM-' + idx), date: dt, year: yr, vessel: ves,
              imo: imo, flag: r.flag || r.flag_state || '—', fleetType: fl,
              port: pt, region: reg, status: st, weapon: wp,
              killed: kk, wounded: ww, missing: mm, casualties: cas, isRepeat: isRep
            };
          }).sort(function (a, b) { return (b.year + b.date).localeCompare(a.year + a.date); });"""

    if old_map in src:
        src = src.replace(old_map, new_map, 1)
        src = src.replace(
            "yearlyDynamics: [], topPorts: [], incidents: incs",
            "yearlyDynamics: Object.keys(yrMap).sort().map(function (y) { return { year: y, total: yrMap[y] }; }), "
            "topPorts: Object.keys(ptMap).map(function (pt) { return { port: pt, count: ptMap[pt] }; }).sort(function (a, b) { return b.count - a.count; }).slice(0, 10), "
            "incidents: incs",
        )
        src = src.replace("casualtiesTotal: k + w + m", "casualtiesTotal: (k + w + m) > 0 ? (k + w + m) : totCas")

    p.write_text(src, encoding="utf-8")
    print("   Оновлено мапінг VDM у index.html")


def main() -> None:
    root = Path(__file__).resolve().parent
    vdm_key = find_vdm_key(root)
    inspect_sources(vdm_key)
    patch_sync_script(root, vdm_key)
    patch_index_html(root, vdm_key)
    print("\n3) Запускаємо scripts/sync_script.py ...")
    subprocess.run([sys.executable, str(root / "scripts" / "sync_script.py")], check=True)


if __name__ == "__main__":
    main()