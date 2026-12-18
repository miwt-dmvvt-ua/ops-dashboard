# apply_vdm_and_dataport_final.py
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

DP_VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"

EXACT_VDM_PY = r'''def _vdm_parse_identifiers(vessel_raw: str) -> tuple[str, str, str, str]:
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


'''

DATAPORT_DIRECT_PY = r'''def _aggregate_dataport_direct(dp_url: str, dp_key: str) -> dict[str, Any]:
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


'''


def main() -> None:
    root = Path(__file__).resolve().parent
    sync_p = root / "scripts" / "sync_script.py"
    src = sync_p.read_text(encoding="utf-8")

    # 1. Замінюємо _vdm_parse_identifiers .. _normalize_vdm_rows
    s1 = src.find("def _vdm_parse_identifiers(")
    if s1 == -1:
        s1 = src.find("def _normalize_vdm_rows(")
    e1 = src.find("def _score_vdm_candidate(")
    assert s1 != -1 and e1 != -1
    src = src[:s1] + EXACT_VDM_PY + src[e1:]

    # 2. Замінюємо _aggregate_dataport_direct
    s2 = src.find("def _aggregate_dataport_direct(")
    e2 = src.find("def _vdm_parse_identifiers(")
    assert s2 != -1 and e2 != -1
    src = src[:s2] + DATAPORT_DIRECT_PY + src[e2:]

    # 3. У _fetch_vdm_integration не продовжуємо на ops_hub.vdm_incidents після public.vessel_incidents, і читаємо app_meta.qa_snapshot
    src = src.replace(
        'if sample_keys & {"vessel_name", "ship_name", "vessel", "vessel_raw", "imo", "incident_date", "attack_date", "location_raw"} or tbl == vdm_table:\n                    norm = _normalize_vdm_rows(rows)\n                    return norm, {"table": f"VesselDamageMonitor ({sc}.{tbl})", "ok": True, "rows": len(rows), "note": "Синхронізовано автоматично"}',
        'if sample_keys & {"vessel_name", "ship_name", "vessel", "vessel_raw", "imo", "incident_date", "attack_date", "location_raw"} or tbl == vdm_table:\n                    as_of = ""\n                    meta_rows = _try_fetch_optional_table(vdm_url, vdm_key, "app_meta", "key.asc", schema=sc)\n                    for mr in (meta_rows or []):\n                        if mr.get("key") == "qa_snapshot" and isinstance(mr.get("value"), dict):\n                            sm = mr["value"].get("sheetMeta") or {}\n                            dates = [str(v.get("asOf") or "") for v in sm.values() if isinstance(v, dict)]\n                            for ds in dates:\n                                dm = re.search(r"(\\d{2}\\.\\d{2}\\.\\d{4})", ds)\n                                if dm: as_of = dm.group(1)\n                    norm = _normalize_vdm_rows(rows, as_of_override=as_of)\n                    return norm, {"table": f"VesselDamageMonitor ({sc}.{tbl})", "ok": True, "rows": len(rows), "note": "Синхронізовано автоматично"}',
    )

    sync_p.write_text(src, encoding="utf-8")
    print("OK: оновлено scripts/sync_script.py")

    # 4. Оновлюємо index.html (використовуємо category_from_color, status_raw, status_fill у live VDM)
    idx_p = root / "index.html"
    idx = idx_p.read_text(encoding="utf-8")
    idx = idx.replace(
        "var fl = String(r.fleet_type || r.vessel_category || r.fleet || (/(тф|торгов|балкер|танкер|суховантаж|cargo|imo\\s*\\d{7})/i.test(vraw + ' ' + (r.cargo_raw || '')) ? 'ТФ' : 'Інші')).trim();",
        "var fl = String(r.category_from_color || r.fleet_type || r.vessel_category || (/(тф|торгов|балкер|танкер|суховантаж|cargo|imo\\s*\\d{7})/i.test(vraw + ' ' + (r.cargo_raw || '')) ? 'ТФ' : 'ДФ/Інші')).trim();",
    )
    idx = idx.replace(
        "var dmLow = (draw + ' ' + mraw).toLowerCase();",
        "var dmLow = (String(r.status_raw || '') + ' ' + draw + ' ' + mraw).toLowerCase();",
    )
    idx = idx.replace(
        "/(вийшл|рейс|експлуатац)/.test(dmLow) ? 'Вийшло з порту / В експлуатації' : 'На плаву'",
        "/(вийшл|рейс|експлуатац)/.test(dmLow) ? 'Вийшло з порту / В експлуатації' : (r.status_fill === '#D0CECE' ? 'Затонуло / На ґрунті' : 'На плаву')",
    )
    idx_p.write_text(idx, encoding="utf-8")
    print("OK: оновлено index.html")

    # 5. Запуск синхронізації
    print("\nЗапускаємо scripts/sync_script.py ...")
    subprocess.run([sys.executable, str(sync_p)], check=True)
    dj = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))
    print("VDM:", json.dumps((dj.get("vesselDamageMonitor") or {}).get("summary"), ensure_ascii=False))
    print("VDM asOfDate:", (dj.get("vesselDamageMonitor") or {}).get("asOfDate"))
    print("DataPort TEU:", dj.get("teuTotal"), "| Номенклатура:", dj.get("cargoNomenclature"))
    for src_diag in (dj.get("opsReportingSync") or {}).get("sources") or []:
        print("SRC:", src_diag)


if __name__ == "__main__":
    main()