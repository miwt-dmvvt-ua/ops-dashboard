# wire_full_ecosystem.py
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

MAIN_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
MAIN_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
DP_VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def get_vdm_key(root: Path) -> str:
    idx = root / "index.html"
    if idx.exists():
        m = re.search(r"vdmKey:\s*'([^']+)'", idx.read_text(encoding="utf-8"))
        if m and m.group(1):
            return m.group(1)
    return MAIN_KEY


def update_sql_views(root: Path) -> None:
    sql_path = root / "sql" / "ops_hub_permissions.sql"
    sql_path.parent.mkdir(exist_ok=True)
    sql_text = """-- 1. Права на існуючі в'юхи ops_hub (АМПУ інциденти та черги каналів)
GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_canal_queues TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_ampu_incidents TO anon, authenticated, service_role;

ALTER VIEW ops_hub.v_ampu_incidents SET (security_invoker = false);
ALTER VIEW ops_hub.v_canal_queues SET (security_invoker = false);

-- 2. Відкриваємо звіти КП «МПРС» з Ops-Reporting (щоб тягнулися свіжі дати після 14.12)
CREATE OR REPLACE VIEW ops_hub.v_mprs_indicators AS
SELECT * FROM ops_reporting.mprs_indicators;

CREATE OR REPLACE VIEW ops_hub.v_operational_reports AS
SELECT * FROM ops_reporting.operational_reports;

GRANT SELECT ON ops_hub.v_mprs_indicators TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_operational_reports TO anon, authenticated, service_role;
ALTER VIEW ops_hub.v_mprs_indicators SET (security_invoker = false);
ALTER VIEW ops_hub.v_operational_reports SET (security_invoker = false);
"""
    sql_path.write_text(sql_text, encoding="utf-8")
    print(f"OK: оновлено {sql_path}")


def patch_sync_script(root: Path, dp_key: str) -> None:
    p = root / "scripts" / "sync_script.py"
    src = p.read_text(encoding="utf-8")

    # 1. Вшиваємо DataPort URL/Key (= той же проєкт ogopbpmxpxjzvzktxder)
    if "DEFAULT_DATAPORT_URL" not in src:
        src = src.replace(
            f'DEFAULT_MAIN_ANON_KEY = "{MAIN_KEY}"',
            f'DEFAULT_MAIN_ANON_KEY = "{MAIN_KEY}"\nDEFAULT_DATAPORT_URL = "{DP_VDM_URL}"\nDEFAULT_DATAPORT_KEY = "{dp_key}"',
            1,
        )
    src = src.replace(
        'dp_url = os.environ.get("DATAPORT_SUPABASE_URL", "").strip()',
        'dp_url = os.environ.get("DATAPORT_SUPABASE_URL", "").strip() or DEFAULT_DATAPORT_URL',
    )
    src = src.replace(
        'dp_key = os.environ.get("DATAPORT_SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.environ.get("DATAPORT_SUPABASE_ANON_KEY", "").strip()',
        'dp_key = os.environ.get("DATAPORT_SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.environ.get("DATAPORT_SUPABASE_ANON_KEY", "").strip() or DEFAULT_DATAPORT_KEY',
    )

    # 2. Точний порт логіки VesselDamageMonitor/js/core/domain.js у Python
    exact_vdm_py = '''def _vdm_parse_identifiers(vessel_raw: str) -> tuple[str, str, str, str]:
    raw = re.sub(r"\\s+", " ", str(vessel_raw or "")).strip()
    imo_m = re.search(r"(?:IMO|ІМО|ИМО)[\\s:№-]*?(\\d{6,7})", raw, re.I)
    mmsi_m = re.search(r"(?:MMSI|ММSI|MMSA)[\\s:№-]*?(\\d{9})", raw, re.I)

    flag = "Не вказано"
    fm = re.search(r"(?:прапор|прап\\.?|пр\\.?)[\\s:—-]*([А-ЯІЇЄҐA-Za-z&'\\s-]+?)(?=[,);\\n]|$)", raw, re.I)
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
            "БАГАМСЬКІ ОСТРОВИ": "Багамські острови", "КАЙМАНОВІ О-ВИ": "Кайманові о-ви",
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
    head = re.sub(r"(?:морський\\s+агент|агент|портовий\\s+оператор|судновласник|власник)\\b.*", "", head, flags=re.I).strip()
    qm = re.search(r'[«"]([^»"]+)[»"]', head)
    if qm:
        name = qm.group(1).strip()
    else:
        name = re.sub(
            r"^(?:т[/\\\\]х|судно-паром|судно|танкер|суховантаж|контейнеровоз|балкер|буксир-штовхач|портовий буксир|морський буксир|річковий буксир|буксир|м/б|несамохідна баржа|самохідна баржа|баржа-проставка|баржа|плавкран|плавучий кран|плавпричал|плавучий причал|ліхтер|земснаряд|шаланда|газовоз|лоцманський катер|ЛК|промірочний катер|водолазний бот|водоналивне судно|пошуково-рятувальне судно|мале гідрографічне судно|МГС|катер|паром|криголам)\\s*",
            "",
            head,
            flags=re.I,
        ).strip()
    return (name or head[:40] or raw[:40]), (imo_m.group(1) if imo_m else ""), (mmsi_m.group(1) if mmsi_m else ""), flag


def _vdm_parse_casualties(casualties_raw: str, damage_raw: str) -> tuple[int, int, int]:
    txt = (str(casualties_raw or "") + "\\n" + str(damage_raw or "")).lower()
    txt = re.sub(r"\\d{1,2}\\.\\d{1,2}\\.\\d{2,5}", " ", txt)
    txt = re.sub(r"\\d{1,2}:\\d{2}", " ", txt)
    txt = re.sub(r"\\b\\d{4}\\s*р\\.?\\s*н\\.?", " ", txt)
    txt = re.sub(r"(?:прк|плрк|лікарн[а-яіїєґ']*|[пП]ричал[а-яіїєґ']*|трюм[а-яіїєґ']*|№)\\s*[-–—№]?\\s*\\d+|\\b\\d+\\s*класу", " ", txt, flags=re.I)
    txt = re.sub(r"врятовано\\s+\\d+\\s+з\\s+\\d+\\s+член[а-яіїєґ']*\\s+екіпажу", " ", txt, flags=re.I)
    txt = re.sub(r"(?:екіпаж|на борту(?:\\s+знаходилось)?)\\s*[-–—:]?\\s*\\d+\\s*(?:осіб|особи|член[а-яіїєґ']*)", " ", txt, flags=re.I)
    txt = re.sub(r"(\\d+\\s*(?:осіб|особи|людин[аи]?))\\s*\\([^)]*\\)", r"\\1", txt, flags=re.I)
    txt = re.sub(r"(загибл[а-яіїєґ']*|загину[а-яіїєґ']*|поранен[а-яіїєґ']*|постраждал[а-яіїєґ']*|безвіст[іи]|госпіталізован[а-яіїєґ']*)(?=\\s+\\d)", r"\\1; ", txt, flags=re.I)

    word_nums = [
        ("один|одного|одному", "1"), ("два|двоє|двох", "2"), ("три|троє|трьох", "3"),
        ("чотири|чотирьох", "4"), ("п['’]?ять|п['’]?ятьох", "5"), ("шість|шістьох|шістьом", "6"),
        ("сім|сімох", "7"), ("вісім|вісьмох", "8"), ("дев['’]?ять|дев['’]?ятьох", "9"), ("десять|десятьох", "10"),
    ]
    for pat, num in word_nums:
        txt = re.sub(rf"(^|[\s(,;:])(?:{pat})(?=[\s),.;:]|$)", rf"\\1{num}", txt, flags=re.I)

    no_killed = bool(re.search(r"(?:загибл[а-яіїєґ']*|жертв)\\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\\s+(?:жертв|загиблих)", txt, re.I))
    no_injured = bool(re.search(r"(?:постраждал[а-яіїєґ']*|поранен[а-яіїєґ']*)\\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\\s+постраждалих", txt, re.I))
    killed = injured = missing = 0

    if not no_killed:
        td = re.search(r"загальна\\s+кількість\\s+загиблих\\s*[-–—:]?\\s*(\\d+)", txt, re.I)
        if td:
            killed = int(td.group(1))
        else:
            k_re = re.compile(r"(\\d+)\\s*(?:-[а-яіїєґ]{0,4})?[^.\\n;\\d]{0,35}?(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*)|(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*|тіл[ао]?\\s*(?:всіх\\s*)?)\\s*[-–—:]?\\s*(\\d+)", re.I)
            for m in k_re.finditer(txt):
                n = int(m.group(1) or m.group(2) or 0)
                if 0 < n < 100:
                    killed += n
            if not killed and ("загинув" in txt or "загинуло" in txt or "загиблі" in txt or "помер від ран" in txt):
                killed = 1

    if not no_injured:
        ti = re.search(r"(?:загальна\\s+)?кількість\\s+постраждалих(?:\\s+на\\s+борту)?\\s*(?:становить|[-–—:])?\\s*(\\d+)", txt, re.I)
        if ti:
            injured = int(ti.group(1))
        else:
            i_re = re.compile(r"(\\d+)\\s*(?:-[а-яіїєґ]{0,4})?[^.\\n;\\d]{0,35}?(?:поранен[а-яіїєґ']*|постражд[а-яіїєґ']*|травмов[а-яіїєґ']*|контуз[а-яіїєґ']*|госпіталіз[а-яіїєґ']*|у тяжкому стані|надано допомогу)|(?:поранено|поранення отримал[а-яіїєґ']*|постраждал[ои]|травмовано|госпіталізовано)\\s*[-–—:]?\\s*(\\d+)", re.I)
            for m in i_re.finditer(txt):
                n = int(m.group(1) or m.group(2) or 0)
                if 0 < n < 100:
                    injured += n
            if not injured and ("поранен" in txt or "контуз" in txt or "травмов" in txt):
                injured = 1

    mm = re.search(r"(\\d+)\\s*(?:-[а-яіїєґ]{0,4})?[^.\\n;\\d]{0,20}?зникл[а-яіїєґ']*\\s*безвіст", txt, re.I)
    if mm:
        missing = int(mm.group(1))
    elif "зникл" in txt and "безвіст" in txt:
        missing = 1
    return killed, injured, missing


def _vdm_detect_status(status_raw: str, measures_raw: str, damage_raw: str, status_fill: str) -> str:
    txt = (str(status_raw or "") + " " + str(measures_raw or "") + " " + str(damage_raw or "")).lower()
    txt = re.sub(r"загроза\\s+затоплення[^.\\n;]{0,30}відсутн[а-яіїєґ']*", " ", txt, flags=re.I)
    txt = re.sub(r"(?:з\\s+метою|для)\\s+(?:уникнення|недопущення)\\s+(?:повно\\w*\\s+|загрози\\s+)?затоплення", " ", txt, flags=re.I)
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
    return "NAME:" + re.sub(r"\\s+", " ", n).strip()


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

        vessel, imo, mmsi, flag = _vdm_parse_identifiers(vraw)
        v_key = _vdm_vessel_key(vessel, imo, mmsi)
        vessel_hits[v_key] += 1

        date_raw = str(r.get("incident_date") or r.get("attack_date") or r.get("date") or "")[:10]
        if not date_raw:
            for txt in (lraw, draw, vraw):
                m_dt = re.search(r"(\\d{2})\\.(\\d{2})\\.(\\d{4})", txt)
                if m_dt:
                    date_raw = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
                    break
        year = str(r.get("year") or (date_raw[:4] if re.match(r"^\\d{4}", date_raw) else "Інше")).strip()
        if not date_raw and re.match(r"^\\d{4}$", year):
            date_raw = f"{year}-01-01"

        port = str(r.get("port") or r.get("port_or_area") or "").strip()
        if not port and lraw:
            port = re.split(r"[,\\n;]", lraw)[0].strip()
        port = port or "Не вказано"
        region = str(r.get("region") or r.get("cluster") or _classify_cluster(port + " " + lraw)).strip()

        fleet_type = _vdm_classify_fleet(vraw, cargo_raw, str(r.get("fleet_from_color") or r.get("fleet_type") or ""))
        status = _vdm_detect_status(sraw or str(r.get("current_status") or ""), mraw, draw, str(r.get("status_fill") or ""))
        k, w, m = _vdm_parse_casualties(craw, draw)
        if r.get("killed"): k = int(r["killed"])
        if r.get("wounded") or r.get("injured"): w = int(r.get("wounded") or r.get("injured"))
        if r.get("missing"): m = int(r["missing"])

        low_d = draw.lower()
        if "бпла" in low_d or "дрон" in low_d or "шахед" in low_d: weapon = "БПЛА"
        elif "ракет" in low_d or "іскандер" in low_d or "оникс" in low_d or "х-" in low_d: weapon = "Ракета"
        elif "мін" in low_d: weapon = "Міна"
        elif "каб" in low_d or "авіа" in low_d: weapon = "Авіаудар / КАБ"
        elif "артил" in low_d or "рсзв" in low_d: weapon = "Артилерія / РСЗВ"
        else: weapon = re.split(r"[,\\n;.]", draw)[0].strip()[:44] or "Невідомо"

        if fleet_type == "ТФ":
            commercial_total += 1
            if status == "Вийшло з порту / В експлуатації":
                commercial_departed += 1
            year_counts[year]["commercial"] += 1
        else:
            year_counts[year]["other"] += 1
        year_counts[year]["total"] += 1

        if status == "Затонуло / На ґрунті": sunk_grounded += 1
        is_vs = status in ("Затонуло / На ґрунті", "Захоплено / Невідомо") or k > 0 or m > 0
        if is_vs: very_serious += 1
        if "дунай" in (region + " " + str(r.get("sheet") or "")).lower() or re.search(r"(ізмаїл|рені|усть-дунайськ|бистре)", (port + " " + lraw).lower()):
            danube_count += 1

        killed += k; wounded += w; missing += m
        status_counts[status] += 1; port_counts[port] += 1; weapon_counts[weapon] += 1

        incidents.append({
            "id": r.get("id") or r.get("seq") or f"VDM-{idx + 1}",
            "date": date_raw, "year": year, "monthLabel": str(r.get("month_label") or ""),
            "vessel": vessel, "vKey": v_key, "imo": imo, "flag": flag, "fleetType": fleet_type,
            "port": port, "region": region, "status": status, "weapon": weapon,
            "killed": k, "wounded": w, "missing": m, "casualties": k + w + m,
            "isRepeat": False, "note": draw or mraw,
        })

    for inc in incidents:
        inc["isRepeat"] = vessel_hits[inc["vKey"]] >= 2
    repeat_hits = sum(1 for inc in incidents if inc["isRepeat"]) - sum(1 for cnt in vessel_hits.values() if cnt >= 2)
    # Додатково рахуємо кількість суден із повторними ураженнями
    repeat_vessels = sum(1 for cnt in vessel_hits.values() if cnt >= 2)

    incidents.sort(key=lambda x: (x["year"], x["date"], str(x["id"])), reverse=True)
    latest_date = as_of_override or next((i["date"] for i in incidents if i["date"] and not i["date"].endswith("-01-01")), "")

    return {
        "source": "VesselDamageMonitor",
        "asOfDate": latest_date,
        "syncedAt": _current_kyiv_timestamp(),
        "summary": {
            "totalIncidents": len(incidents),
            "uniqueVessels": len(vessel_hits),
            "repeatVessels": repeat_vessels,
            "repeatHits": max(repeat_hits, 0),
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
    s_pos = src.find("def _normalize_vdm_rows(")
    e_pos = src.find("def _score_vdm_candidate(")
    if s_pos == -1:
        s_pos = src.find("def _vdm_parse_identifiers(")
    assert s_pos != -1 and e_pos != -1, "Не знайдено блок VDM у sync_script.py"
    src = src[:s_pos] + exact_vdm_py + src[e_pos:]

    # 3. Додаємо агрегацію TEU та номенклатури вантажів у DataPort + NeedsList у _collect_extended_integrations
    if "cargoNomenclature" not in src:
        src = src.replace(
            '        if "teu" in str(r.get("unit") or "тис. тонн").lower():\n                continue',
            '        unit_low = str(r.get("unit") or "тис. тонн").lower()\n            if "teu" in unit_low:\n                teu_total += float(r.get("volume") or 0.0)\n                continue',
        )
        src = src.replace(
            '        max_d = ""',
            '        max_d = ""\n        teu_total = 0.0\n        cargo_groups: dict[str, float] = defaultdict(float)',
        )
        src = src.replace(
            '            if "зерн" in (str(r.get("group_level_1") or "") + " " + str(r.get("group_level_2") or "")).lower():\n                b["grain_kt"] += vol',
            '            g1 = str(r.get("group_level_1") or "Інше").strip()\n            if rdate[:7] == max_d[:7]: cargo_groups[g1] += vol\n            if "зерн" in (g1 + " " + str(r.get("group_level_2") or "")).lower():\n                b["grain_kt"] += vol',
        )
        src = src.replace(
            '        if max_d: meta["cargoLatestDate"] = max_d',
            '        if max_d: meta["cargoLatestDate"] = max_d\n        out["cargoNomenclature"] = sorted([{"group": k, "kt": round(v, 2)} for k, v in cargo_groups.items()], key=lambda x: x["kt"], reverse=True)[:12]\n        out["teuTotal"] = round(teu_total, 1)',
        )

    # 4. Читаємо ops_hub.v_mprs_indicators (якщо вже відкрито SQL-скриптом) та NeedsList (nl_needs)
    if "v_mprs_indicators" not in src:
        src = src.replace(
            '    ext_data = _collect_extended_integrations(supabase_url, api_key, service_key, fallback)',
            '''    ext_data = _collect_extended_integrations(supabase_url, api_key, service_key, fallback)
    mprs_ops = _try_fetch_optional_table(supabase_url, api_key, "v_mprs_indicators", "id.desc", schema="ops_hub")
    if mprs_ops:
        ext_data["opsMprsIndicators"] = mprs_ops[:5]
    nl_needs = _try_fetch_optional_table(supabase_url, api_key, "nl_needs", "id.desc", schema="public")
    if nl_needs is not None:
        open_n = [x for x in nl_needs if str(x.get("status") or "").lower() not in ("closed", "completed", "done", "виконано", "закрито")]
        ext_data["needsSummary"] = {"total": len(nl_needs), "open": len(open_n), "closed": len(nl_needs) - len(open_n)}''',
        )

    p.write_text(src, encoding="utf-8")
    print(f"OK: оновлено {p}")


def patch_index_html(root: Path, dp_key: str) -> None:
    p = root / "index.html"
    src = p.read_text(encoding="utf-8")

    # Гарантуємо правильний масив VDM + номенклатуру вантажів DataPort + NeedsList
    if "cargoNomenclature:" not in src:
        src = src.replace(
            "dataportMeta: {},",
            "dataportMeta: {}, cargoNomenclature: [], teuTotal: 0, needsSummary: null,",
            1,
        )
    if "data.cargoNomenclature" not in src:
        src = src.replace(
            "if (data.dataportMeta) state.dataportMeta = data.dataportMeta;",
            "if (data.dataportMeta) state.dataportMeta = data.dataportMeta;\n      if (Array.isArray(data.cargoNomenclature)) state.cargoNomenclature = data.cargoNomenclature;\n      if (data.teuTotal != null) state.teuTotal = Number(data.teuTotal) || 0;\n      if (data.needsSummary) state.needsSummary = data.needsSummary;",
            1,
        )

    # Відображаємо у шапці VDM repeatVessels (якщо є) і короткий рядок у АМПУ з summary_notes
    src = src.replace(
        "vdmSum ? ('унік. ' + vdmSum.uniqueVessels + ' · повт. ' + vdmSum.repeatHits)",
        "vdmSum ? ('унік. ' + vdmSum.uniqueVessels + ' · повт. ' + (vdmSum.repeatVessels != null ? vdmSum.repeatVessels : vdmSum.repeatHits))",
    )

    # У модалці «Перевалка» додаємо вкладку «Номенклатура та TEU»
    if "nomenclature" not in src:
        src = src.replace(
            "renderTabs([{ key: 'all', label: 'Усі порти' }, { key: 'great_odessa', label: 'Велика Одеса' }, { key: 'danube', label: 'Дунайський кластер' }]);",
            "renderTabs([{ key: 'all', label: 'Усі порти' }, { key: 'great_odessa', label: 'Велика Одеса' }, { key: 'danube', label: 'Дунайський кластер' }, { key: 'nomenclature', label: 'Номенклатура вантажів (' + state.cargoNomenclature.length + ')' }]);",
        )
        src = src.replace(
            "var cPer = populatePeriodSelect(getUniqueSortedValues(state.portCargoStats, function (r) { return r.period; }), 'Усі періоди');",
            "if (state.modalFilter === 'nomenclature') {\n          populatePeriodSelect([], null);\n          var nom = state.cargoNomenclature.filter(function (n) { return matchesQ([n.group], q); });\n          renderVirtualizedTable(body, '<th>Номенклатура (DataPort)</th><th class=\"num-cell\">Обсяг, тис. т</th>', nom, function (n) {\n            return '<tr><td><strong>' + esc(n.group) + '</strong></td><td class=\"num-cell\"><strong>' + fmtKt(n.kt) + '</strong></td></tr>';\n          }, 'Немає номенклатури', 'Виконайте синхронізацію з DataPort.');\n          setText('modal-footer-left', 'Груп вантажів: ' + nom.length + (state.teuTotal ? (' · TEU: ' + fmtNum(state.teuTotal)) : ''));\n          return;\n        }\n        var cPer = populatePeriodSelect(getUniqueSortedValues(state.portCargoStats, function (r) { return r.period; }), 'Усі періоди');",
        )

    p.write_text(src, encoding="utf-8")
    print(f"OK: оновлено {p}")


def main() -> None:
    root = Path(__file__).resolve().parent
    dp_key = get_vdm_key(root)
    update_sql_views(root)
    patch_sync_script(root, dp_key)
    patch_index_html(root, dp_key)

    print("\nЗапускаємо python scripts/sync_script.py ...")
    subprocess.run([sys.executable, str(root / "scripts" / "sync_script.py")], check=True)

    data = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))
    vdm = (data.get("vesselDamageMonitor") or {}).get("summary") or {}
    print("\n=== ПІДСУМОК СИНХРОНІЗАЦІЇ ===")
    print("VDM:", json.dumps(vdm, ensure_ascii=False))
    print("DataPort meta:", json.dumps(data.get("dataportMeta"), ensure_ascii=False))
    print("TEU:", data.get("teuTotal"), "| Номенклатура:", len(data.get("cargoNomenclature") or []))
    print("NeedsList:", json.dumps(data.get("needsSummary"), ensure_ascii=False))


if __name__ == "__main__":
    main()