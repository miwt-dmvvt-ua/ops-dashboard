# finish_dataport_and_browser_vdm.py
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

DP_VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def main() -> None:
    root = Path(__file__).resolve().parent
    idx_p = root / "index.html"
    idx = idx_p.read_text(encoding="utf-8")
    m = re.search(r"vdmKey:\s*'([^']+)'", idx)
    dp_key = m.group(1) if m else ""
    assert dp_key, "Не знайдено vdmKey в index.html"

    # 1. Виправляємо dp_url / dp_key у scripts/sync_script.py
    sync_p = root / "scripts" / "sync_script.py"
    s = sync_p.read_text(encoding="utf-8")
    s, n = re.subn(
        r"dp_url\s*=.*?\n\s*dp_key\s*=.*?(?=\n\s*if dp_url and dp_key:)",
        f'dp_url = os.environ.get("DATAPORT_SUPABASE_URL", "").strip() or DEFAULT_DATAPORT_URL\n'
        f'    dp_key = (\n'
        f'        os.environ.get("DATAPORT_SUPABASE_SERVICE_ROLE_KEY", "").strip()\n'
        f'        or os.environ.get("DATAPORT_SUPABASE_ANON_KEY", "").strip()\n'
        f'        or DEFAULT_DATAPORT_KEY\n'
        f'    )',
        s,
        count=1,
        flags=re.DOTALL,
    )
    assert n == 1, "Не знайдено блок dp_url/dp_key"
    sync_p.write_text(s, encoding="utf-8")
    print("OK: підключено DataPort ключ у scripts/sync_script.py")

    # 2. Вирівнюємо точний JS-парсер VDM (domain.js) у index.html, щоб live-оновлення в браузері теж давало 269 / 21 / 160 (55/99/6)
    s_js = idx.find("        if (raw && Array.isArray(raw)) {")
    e_js = idx.find("        } else if (raw && raw.incidents) {", s_js)
    assert s_js != -1 and e_js != -1, "Не знайдено JS VDM мапер в index.html"

    exact_vdm_js = r'''        if (raw && Array.isArray(raw)) {
          function vdmIds(vRaw) {
            var r = String(vRaw || '').replace(/\s+/g, ' ').trim();
            var imo = (r.match(/(?:IMO|ІМО|ИМО)[\s:№-]*?(\d{6,7})/i) || [])[1] || '';
            var mmsi = (r.match(/(?:MMSI|ММSI|MMSA)[\s:№-]*?(\d{9})/i) || [])[1] || '';
            var head = r.split('(')[0].replace(/(?:морський\s+агент|агент|портовий\s+оператор|судновласник|власник)\b.*/i, '').trim();
            var qm = head.match(/[«"]([^»"]+)[»"]/);
            var nm = qm ? qm[1].trim() : head.replace(/^(?:т[\/\\]х|судно-паром|судно|танкер|суховантаж|контейнеровоз|балкер|буксир-штовхач|портовий буксир|морський буксир|річковий буксир|буксир|м\/б|несамохідна баржа|самохідна баржа|баржа-проставка|баржа|плавкран|плавучий кран|плавпричал|плавучий причал|ліхтер|земснаряд|шаланда|газовоз|лоцманський катер|ЛК|промірочний катер|водолазний бот|водоналивне судно|пошуково-рятувальне судно|мале гідрографічне судно|МГС|катер|паром|криголам)\s*/i, '').trim();
            return { name: nm || head.slice(0, 40) || r.slice(0, 40), imo: imo, mmsi: mmsi };
          }
          function vdmKey(name, imo, mmsi) {
            if (imo) return 'IMO:' + imo;
            if (mmsi) return 'MMSI:' + mmsi;
            return 'NAME:' + String(name || '').toUpperCase().replace(/[«»"'`]/g, '').replace(/SAMRODDHI/g, 'SAMRIDDHI').replace(/CHASCAIS/g, 'CASCAIS').replace(/MIAMY/g, 'MIAMI').replace(/NATHAN/g, 'NATAN').replace(/ИЛЬЯ МУРОМЕЦ/g, 'ІЛЛЯ МУРОМЕЦЬ').replace(/ИНГУЛЬСКИЙ/g, 'ІНГУЛЬСЬКИЙ').replace(/ВОЛГОНЕФТЬ-25/g, 'VOLGONEFT 25').replace(/\s+/g, ' ').trim();
          }
          function vdmCas(cRaw, dRaw) {
            var txt = (String(cRaw || '') + '\n' + String(dRaw || '')).toLowerCase()
              .replace(/\d{1,2}\.\d{1,2}\.\d{2,5}/g, ' ').replace(/\d{1,2}:\d{2}/g, ' ').replace(/\b\d{4}\s*р\.?\s*н\.?/g, ' ')
              .replace(/(?:прк|плрк|лікарн[а-яіїєґ']*|причал[а-яіїєґ']*|трюм[а-яіїєґ']*|№)\s*[-–—№]?\s*\d+|\b\d+\s*класу/gi, ' ')
              .replace(/врятовано\s+\d+\s+з\s+\d+\s+член[а-яіїєґ']*\s+екіпажу/gi, ' ')
              .replace(/(?:екіпаж|на борту(?:\s+знаходилось)?)\s*[-–—:]?\s*\d+\s*(?:осіб|особи|член[а-яіїєґ']*)/gi, ' ')
              .replace(/(\d+\s*(?:осіб|особи|людин[аи]?))\s*\([^)]*\)/gi, '$1')
              .replace(/(загибл[а-яіїєґ']*|загину[а-яіїєґ']*|поранен[а-яіїєґ']*|постраждал[а-яіїєґ']*|безвіст[іи]|госпіталізован[а-яіїєґ']*)(?=\s+\d)/gi, '$1; ');
            var wn = [['один|одного|одному','1'],['два|двоє|двох','2'],['три|троє|трьох','3'],['чотири|чотирьох','4'],["п['’]?ять|п['’]?ятьох",'5'],['шість|шістьох|шістьом','6'],['сім|сімох','7'],['вісім|вісьмох','8'],["дев['’]?ять|дев['’]?ятьох",'9'],['десять|десятьох','10']];
            wn.forEach(function (w) { txt = txt.replace(new RegExp('(^|[\\s(,;:])(?:' + w[0] + ')(?=[\\s),.;:]|$)', 'gi'), '$1' + w[1]); });
            var noK = /(?:загибл[а-яіїєґ']*|жертв)\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\s+(?:жертв|загиблих)/i.test(txt);
            var noI = /(?:постраждал[а-яіїєґ']*|поранен[а-яіїєґ']*)\s*(?:немає|нема|відсутн[а-яіїєґ']*)|без\s+постраждалих/i.test(txt);
            var k = 0, i = 0, m = 0, match;
            if (!noK) {
              var td = txt.match(/загальна\s+кількість\s+загиблих\s*[-–—:]?\s*(\d+)/i);
              if (td) k = +td[1];
              else {
                var kRe = /(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,35}?(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*)|(?:загибл[а-яіїєґ']*|загину[а-яіїєґ']*|тіл[ао]?\s*(?:всіх\s*)?)\s*[-–—:]?\s*(\d+)/gi;
                while ((match = kRe.exec(txt)) !== null) { var n1 = +(match[1] || match[2] || 0); if (n1 > 0 && n1 < 100) k += n1; }
                if (!k && (txt.indexOf('загинув') !== -1 || txt.indexOf('загинуло') !== -1 || txt.indexOf('загиблі') !== -1 || txt.indexOf('помер від ран') !== -1)) k = 1;
              }
            }
            if (!noI) {
              var ti = txt.match(/(?:загальна\s+)?кількість\s+постраждалих(?:\s+на\s+борту)?\s*(?:становить|[-–—:])?\s*(\d+)/i);
              if (ti) i = +ti[1];
              else {
                var iRe = /(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,35}?(?:поранен[а-яіїєґ']*|постражд[а-яіїєґ']*|травмов[а-яіїєґ']*|контуз[а-яіїєґ']*|госпіталіз[а-яіїєґ']*|у тяжкому стані|надано допомогу)|(?:поранено|поранення отримал[а-яіїєґ']*|постраждал[ои]|травмовано|госпіталізовано)\s*[-–—:]?\s*(\d+)/gi;
                while ((match = iRe.exec(txt)) !== null) { var n2 = +(match[1] || match[2] || 0); if (n2 > 0 && n2 < 100) i += n2; }
                if (!i && (txt.indexOf('поранен') !== -1 || txt.indexOf('контуз') !== -1 || txt.indexOf('травмов') !== -1)) i = 1;
              }
            }
            var mm = txt.match(/(\d+)\s*(?:-[а-яіїєґ]{0,4})?[^.\n;\d]{0,20}?зникл[а-яіїєґ']*\s*безвіст/i);
            if (mm) m = +mm[1]; else if (txt.indexOf('зникл') !== -1 && txt.indexOf('безвіст') !== -1) m = 1;
            return { k: k, w: i, m: m };
          }
          var hits = Object.create(null), kSum = 0, wSum = 0, mSum = 0, sg = 0, cf = 0, dep = 0, vs = 0;
          var yrMap = Object.create(null), ptMap = Object.create(null);
          var incs = raw.map(function (r, idx) {
            var vraw = String(r.vessel_raw || r.vessel_name || '').trim(), lraw = String(r.location_raw || '').trim();
            var draw = String(r.damage_raw || '').trim(), craw = String(r.casualties_raw || '').trim(), mraw = String(r.measures_raw || '').trim();
            var ids = vdmIds(vraw), vk = vdmKey(ids.name, ids.imo, ids.mmsi);
            hits[vk] = (hits[vk] || 0) + 1;
            var dt = String(r.incident_date || r.attack_date || r.date || '').slice(0, 10);
            if (!dt) { var dm = (draw + ' ' + lraw + ' ' + vraw).match(/(\d{2})\.(\d{2})\.(\d{4})/); if (dm) dt = dm[3] + '-' + dm[2] + '-' + dm[1]; }
            var yr = String(r.year || dt.slice(0, 4) || 'Інше'); if (!dt && /^\d{4}$/.test(yr)) dt = yr + '-01-01';
            var pt = String(r.port || r.port_or_area || (lraw.split(/[,\n;]/)[0]) || 'Не вказано').trim();
            var reg = String(r.region || r.cluster || classifyCluster(pt + ' ' + lraw)).trim();
            var fc = String(r.category_from_color || r.fleet_type || '');
            var fl = fc || (/(тф|торгов|балкер|танкер|суховантаж|cargo)/i.test(vraw) ? 'ТФ' : 'ДФ');
            var stTxt = (String(r.status_raw || '') + ' ' + mraw + ' ' + draw).toLowerCase().replace(/загроза\s+затоплення[^.\n;]{0,30}відсутн[а-яіїєґ']*/gi, ' ');
            var st = /(затонул|лягло на ґрунт|ліг на грунт|перекинул)/.test(stTxt) || r.status_fill === '#D0CECE' ? 'Затонуло / На ґрунті' :
                     /(захоплене|зникла з радару|невідоме)/.test(stTxt) ? 'Захоплено / Невідомо' :
                     /(вийшло з порту|вийшов з порту|вийшло в рейс|в експлуатації|відремонтовано)/.test(stTxt) ? 'Вийшло з порту / В експлуатації' : 'На плаву (в порту / відстій)';
            var wp = /бпла|дрон|шахед/i.test(draw) ? 'БПЛА' : /ракет|іскандер|оникс|х-/i.test(draw) ? 'Ракета' : /мін/i.test(draw) ? 'Міна' : /каб|авіа/i.test(draw) ? 'КАБ' : (draw.split(/[,\n;.]/)[0].slice(0, 40) || '—');
            var cas = vdmCas(craw, draw);
            kSum += cas.k; wSum += cas.w; mSum += cas.m;
            if (fl === 'ТФ') { cf++; if (st === 'Вийшло з порту / В експлуатації') dep++; }
            if (st === 'Затонуло / На ґрунті') sg++;
            if (st === 'Затонуло / На ґрунті' || st === 'Захоплено / Невідомо' || cas.k > 0 || cas.m > 0) vs++;
            yrMap[yr] = (yrMap[yr] || 0) + 1; ptMap[pt] = (ptMap[pt] || 0) + 1;
            return { id: r.id || r.seq || ('VDM-' + idx), date: dt, year: yr, vessel: ids.name, vKey: vk, imo: ids.imo, flag: '—', fleetType: fl, port: pt, region: reg, status: st, weapon: wp, killed: cas.k, wounded: cas.w, missing: cas.m, casualties: cas.k + cas.w + cas.m, isRepeat: false };
          });
          var repV = 0, repH = 0;
          Object.keys(hits).forEach(function (k) { if (hits[k] >= 2) { repV++; repH += hits[k] - 1; } });
          incs.forEach(function (x) { x.isRepeat = hits[x.vKey] >= 2; });
          incs.sort(function (a, b) { return (b.year + b.date).localeCompare(a.year + a.date); });
          var prevAsOf = (state.vesselDamageMonitor && state.vesselDamageMonitor.asOfDate) || '';
          state.vesselDamageMonitor = {
            source: srcLabel, asOfDate: prevAsOf || (incs[0] && incs[0].date) || '',
            summary: { totalIncidents: incs.length, uniqueVessels: Object.keys(hits).length, repeatVessels: repV, repeatHits: repH, commercialFleet: cf, commercialDeparted: dep, sunkOrGrounded: sg, verySeriousImo: vs, casualtiesTotal: kSum + wSum + mSum, killed: kSum, wounded: wSum, missing: mSum },
            yearlyDynamics: Object.keys(yrMap).sort().map(function (y) { return { year: y, total: yrMap[y] }; }),
            topPorts: Object.keys(ptMap).map(function (pt) { return { port: pt, count: ptMap[pt] }; }).sort(function (a, b) { return b.count - a.count; }).slice(0, 10),
            incidents: incs
          };
          state.vdmDiag = { ok: true, url: vUrl, note: 'Підключено: ' + srcLabel, tables: state.vdmDiag.tables };
          state.syncDiagnostics.push({ table: srcLabel, ok: true, rows: incs.length, note: 'Live VDM' });
'''
    idx = idx[:s_js] + exact_vdm_js + idx[e_js:]
    idx_p.write_text(idx, encoding="utf-8")
    print("OK: оновлено точний JS-парсер VDM в index.html")

    # 3. Запускаємо синхронізацію
    print("\nЗапускаємо scripts/sync_script.py ...")
    subprocess.run([sys.executable, str(sync_p)], check=True)
    dj = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))
    print("DataPort meta:", json.dumps(dj.get("dataportMeta"), ensure_ascii=False))
    print("DataPort TEU:", dj.get("teuTotal"), "| Номенклатура (шт.):", len(dj.get("cargoNomenclature") or []))
    if dj.get("cargoNomenclature"):
        print("Топ-5 вантажів:", dj["cargoNomenclature"][:5])


if __name__ == "__main__":
    main()