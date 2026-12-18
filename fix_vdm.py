# fix_vdm.py
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

DEFAULT_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
DEFAULT_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"


def replace_between(src: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    s = src.find(start_marker)
    if s == -1:
        raise RuntimeError(f"Не знайдено початок [{label}]: {start_marker}")
    e = src.find(end_marker, s)
    if e == -1:
        raise RuntimeError(f"Не знайдено кінець [{label}]: {end_marker}")
    return src[:s] + replacement + src[e:]


def patch_index_html(root: Path) -> None:
    p = root / "index.html"
    src = p.read_text(encoding="utf-8")

    # 1. Додаємо state.vdmDiag для прозорої діагностики у модалці
    if "vdmDiag:" not in src:
        src = src.replace(
            "vesselDamageMonitor: null,",
            "vesselDamageMonitor: null, vdmDiag: { ok: false, note: '', tables: [], url: '' },",
            1,
        )

    # 2. Оновлюємо вкладку VDM у модалці: показуємо діагностику + клікабельні знайдені таблиці
    vdm_ui_new = """        if (state.modalFilter === 'vdm') {
          populatePeriodSelect([], null);
          if (!vdm || !vdm.incidents || !vdm.incidents.length) {
            var vd = state.vdmDiag || {};
            var tblBtns = (vd.tables || []).map(function (t) {
              return '<button type="button" class="btn-control vdm-pick-tbl" data-tbl="' + esc(t) + '" style="font-size:.78rem;padding:.2rem .5rem">' + esc(t) + '</button>';
            }).join(' ');
            body.innerHTML =
              '<div class="notice-banner">' +
                '<strong>VesselDamageMonitor: дані не знайдено</strong>' +
                '<div style="margin-top:.3rem">Запит до: <code>' + esc(vd.url || ui.vdmUrl || SUPABASE_CONFIG.url) + '</code></div>' +
                '<div style="margin-top:.25rem">Причина: <b>' + esc(vd.note || 'Таблиця інцидентів відсутня або закрита правами доступу (RLS / GRANT)') + '</b></div>' +
                (tblBtns ? '<div style="margin-top:.45rem"><span class="field-label">Виявлені в Supabase таблиці (натисніть, щоб перевірити як джерело VDM):</span><div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.25rem">' + tblBtns + '</div></div>' : '') +
                '<div style="margin-top:.55rem;display:flex;gap:.45rem;flex-wrap:wrap;align-items:center">' +
                  '<input type="text" id="vdm-quick-tbl" class="field-input" placeholder="Вкажіть таблицю (напр. ops_hub.vdm_incidents)" value="' + esc(ui.vdmTable || '') + '" style="min-width:16rem">' +
                  '<button type="button" class="btn-control btn-primary-action" id="vdm-quick-test">Підключити</button>' +
                '</div>' +
              '</div>';
            if ($('vdm-quick-test')) {
              $('vdm-quick-test').onclick = function () {
                ui.vdmTable = ($('vdm-quick-tbl').value || '').trim();
                saveUI(); manualRefresh().then(renderActiveModalBody);
              };
            }
            body.querySelectorAll('.vdm-pick-tbl').forEach(function (b) {
              b.onclick = function () {
                ui.vdmTable = b.getAttribute('data-tbl');
                saveUI(); manualRefresh().then(renderActiveModalBody);
              };
            });
            setText('modal-footer-left', 'VDM: ' + (vd.note || 'потрібна таблиця'));
          } else {"""

    src = replace_between(
        src,
        "        if (state.modalFilter === 'vdm') {",
        "            var years = getUniqueSortedValues(vdm.incidents,",
        vdm_ui_new + "\n",
        "vdm-modal-empty",
    )

    # 3. Замінюємо loadLiveVdm() + додаємо OpenAPI виявлення (paths + definitions) і JSONB розпаковку
    vdm_loader_new = """    async function discoverSupabaseTables(cfg, schema) {
      try {
        var base = cfg.url.replace(/\\/+$/, '');
        var h = { apikey: cfg.anonKey, Accept: 'application/openapi+json' };
        if (cfg.anonKey.split('.').length === 3) h.Authorization = 'Bearer ' + cfg.anonKey;
        if (schema && schema !== 'public') h['Accept-Profile'] = schema;
        var resp = await fetch(base + '/rest/v1/', { cache: 'no-store', headers: h });
        if (!resp.ok) return { _err: 'HTTP ' + resp.status, _tables: {} };
        var spec = await resp.json();
        var defs = spec.definitions || (spec.components && spec.components.schemas) || {};
        var tables = {};
        Object.keys(defs).forEach(function (t) {
          var props = defs[t] && defs[t].properties;
          tables[t] = props ? Object.keys(props) : [];
        });
        if (spec.paths) {
          Object.keys(spec.paths).forEach(function (pth) {
            var name = pth.replace(/^\\//, '');
            if (name && name.indexOf('rpc/') !== 0 && !tables[name]) tables[name] = [];
          });
        }
        return { _err: '', _tables: tables };
      } catch (e) { return { _err: e.message, _tables: {} }; }
    }

    function unwrapVdmRows(raw) {
      if (!Array.isArray(raw) || !raw.length) return [];
      // Якщо це таблиця стану (1 рядок з JSONB-масивом data/incidents/payload/records)
      if (raw.length <= 5 && typeof raw[0] === 'object') {
        for (var i = 0; i < raw.length; i++) {
          var r = raw[i];
          var arr = r.incidents || r.data || r.records || r.rows || (r.payload && (r.payload.incidents || r.payload.data || r.payload));
          if (Array.isArray(arr) && arr.length) return arr;
        }
      }
      return raw;
    }

    async function loadLiveVdm() {
      var vUrl = (ui.vdmUrl || SUPABASE_CONFIG.url || '').trim();
      var vKey = (ui.vdmKey || SUPABASE_CONFIG.anonKey || '').trim();
      var vJson = (ui.vdmJsonUrl || '').trim();
      state.vdmDiag = { ok: false, url: vJson || vUrl, note: '', tables: [] };
      if (!vJson && (!vUrl || !vKey)) { state.vdmDiag.note = 'Не вказано URL або Key'; return; }

      try {
        var raw = null, srcLabel = 'VesselDamageMonitor';
        if (vJson) {
          var r = await fetch(vJson, { cache: 'no-store' });
          if (!r.ok) throw new Error('HTTP ' + r.status);
          raw = await r.json();
        } else {
          var skipKnown = { sar_metrics:1, operating_ports:1, channels_status:1, seaports:1, port_facilities:1, sar_units:1, sar_kpi_events:1, vessel_breakdown:1, convention_vessels:1, v_canal_queues:1, v_ampu_incidents:1, dataport_snapshot:1 };
          var cands = [];
          if (ui.vdmTable && ui.vdmTable.trim()) {
            var vt = ui.vdmTable.trim();
            if (vt.indexOf('.') !== -1) { var sp = vt.split('.'); cands.push({ s: sp[0], t: sp[1], forced: true }); }
            else { cands.push({ s: 'public', t: vt, forced: true }, { s: 'ops_hub', t: vt, forced: true }, { s: 'vdm', t: vt, forced: true }); }
          }
          var discovered = [];
          for (var si = 0; si < 3; si++) {
            var sch = ['public', 'ops_hub', 'vdm'][si];
            var disc = await discoverSupabaseTables({ url: vUrl, anonKey: vKey }, sch);
            var tmap = disc._tables || {};
            Object.keys(tmap).map(function (t) {
              discovered.push(sch + '.' + t);
              if (skipKnown[t]) return { s: sch, t: t, score: -100 };
              var cols = (tmap[t] || []).map(function (c) { return c.toLowerCase(); });
              var sc = 0, tl = t.toLowerCase();
              if (/(vdm|damage|vessel_inc|ship_inc|attack|damaged)/.test(tl)) sc += 5;
              else if (/(incident|vessel|ship)/.test(tl)) sc += 3;
              if (cols.some(function (c) { return /^(vessel_name|ship_name|vessel|name)$/.test(c); })) sc += 2;
              if (cols.some(function (c) { return /^(incident_date|attack_date|damage_date|event_date|date)$/.test(c); })) sc += 2;
              if (cols.some(function (c) { return /^(imo|killed|wounded|casualties|weapon|fleet_type|incidents|data)$/.test(c); })) sc += 2;
              return { s: sch, t: t, score: sc };
            }).sort(function (a, b) { return b.score - a.score; }).forEach(function (x) {
              if (x.score >= 3) cands.push({ s: x.s, t: x.t, forced: false });
            });
          }
          state.vdmDiag.tables = discovered;
          ['v_incidents', 'vessel_incidents', 'incidents', 'damaged_vessels', 'vessel_damage_incidents', 'vdm_incidents', 'ship_incidents', 'v_vessel_damage', 'app_state'].forEach(function (t) {
            cands.push({ s: 'public', t: t, forced: false }, { s: 'ops_hub', t: t, forced: false });
          });

          var errs = [];
          for (var i = 0; i < cands.length; i++) {
            try {
              var probe = await fetchSupabase({ url: vUrl, anonKey: vKey }, cands[i].t + '?select=*&limit=2000', cands[i].s);
              var unwrapped = unwrapVdmRows(probe);
              if (Array.isArray(unwrapped) && unwrapped.length > 0) {
                var keys = Object.keys(unwrapped[0]).map(function (k) { return k.toLowerCase(); });
                var looksLikeVdm = cands[i].forced || keys.some(function (k) {
                  return /^(vessel_name|ship_name|vessel|imo|incident_date|attack_date|damage_date|killed|wounded|casualties|weapon)$/.test(k);
                });
                if (looksLikeVdm) {
                  raw = unwrapped;
                  srcLabel = 'VesselDamageMonitor (' + cands[i].s + '.' + cands[i].t + ')';
                  break;
                }
              }
            } catch (e) {
              if (cands[i].forced || discovered.indexOf(cands[i].s + '.' + cands[i].t) !== -1) {
                errs.push(cands[i].s + '.' + cands[i].t + ': ' + e.message);
              }
            }
          }
          if (!raw) {
            state.vdmDiag.note = errs.length ? errs.slice(0, 3).join(' · ') : ('Жодна з ' + discovered.length + ' знайдених таблиць не містить даних інцидентів суден (або таблиця VDM лежить в іншому проєкті Supabase).');
            state.syncDiagnostics.push({ table: 'VesselDamageMonitor', ok: false, rows: 0, note: state.vdmDiag.note });
            return;
          }
        }

        if (raw && Array.isArray(raw)) {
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
          }).sort(function (a, b) { return b.date.localeCompare(a.date); });
          state.vesselDamageMonitor = {
            source: srcLabel, asOfDate: (incs[0] && incs[0].date) || '',
            summary: {
              totalIncidents: incs.length, uniqueVessels: Object.keys(uniq).length, repeatHits: rep,
              commercialFleet: cf, commercialDeparted: 0, sunkOrGrounded: sg, verySeriousImo: 0,
              casualtiesTotal: k + w + m, killed: k, wounded: w, missing: m
            },
            yearlyDynamics: [], topPorts: [], incidents: incs
          };
          state.vdmDiag = { ok: true, url: vUrl, note: 'Підключено: ' + srcLabel, tables: state.vdmDiag.tables };
          state.syncDiagnostics.push({ table: srcLabel, ok: true, rows: incs.length, note: 'Live VDM' });
        } else if (raw && raw.incidents) {
          state.vesselDamageMonitor = raw;
          state.vdmDiag = { ok: true, url: vJson, note: 'JSON', tables: [] };
          state.syncDiagnostics.push({ table: srcLabel, ok: true, rows: raw.incidents.length, note: 'Live VDM JSON' });
        }
      } catch (e) {
        state.vdmDiag.note = e.message;
        state.syncDiagnostics.push({ table: 'VesselDamageMonitor', ok: false, rows: 0, note: e.message });
      }
    }

"""

    src = replace_between(
        src,
        "    async function " + ("discoverSupabaseTables" if "async function discoverSupabaseTables" in src else "loadLiveVdm"),
        "    async function loadLiveSupabase()",
        vdm_loader_new,
        "vdm-loader",
    )

    # 4. Виправляємо сортування sar_kpi_events та 36-год вікно для звіту 17.12 + авто-оновлення після Налаштувань
    src = src.replace("{ table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=sort_order.asc' }", "{ table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=id.desc' }")
    if "km[k].events.sort" not in src:
        src = src.replace(
            "km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });\n        });",
            "km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });\n        });\n        Object.keys(km).forEach(function (k) { km[k].events.sort(function (a, b) { return (parseKyivEventMs(b.time) || 0) - (parseKyivEventMs(a.time) || 0); }); });",
        )
    src = src.replace("ageHours <= 24", "ageHours <= 36").replace("(nowMs - ms) <= 24 * 3600 * 1000", "(nowMs - ms) <= 36 * 3600 * 1000")

    if "vdmDirty" not in src:
        src = src.replace(
            "      dlg.addEventListener('input', function (ev) {\n        var k = ev.target.dataset.k; if (!k) return;\n        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;\n        saveUI();\n      });",
            "      var vdmDirty = false;\n      dlg.addEventListener('input', function (ev) {\n        var k = ev.target.dataset.k; if (!k) return;\n        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;\n        if (/^vdm/.test(k)) vdmDirty = true;\n        saveUI();\n      });\n      dlg.addEventListener('close', function () { if (vdmDirty) { vdmDirty = false; manualRefresh(); } });",
        )

    p.write_text(src, encoding="utf-8")
    print("OK: index.html оновлено.")


def diagnose_supabase_tables() -> None:
    url = os.environ.get("SUPABASE_URL", "").strip() or DEFAULT_URL
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.environ.get("SUPABASE_ANON_KEY", "").strip() or DEFAULT_KEY
    print(f"\n--- Діагностика Supabase ({url}) ---")
    for schema in ("public", "ops_hub"):
        try:
            headers = {"apikey": key, "Accept": "application/openapi+json"}
            if schema != "public":
                headers["Accept-Profile"] = schema
            with urlopen(Request(f"{url}/rest/v1/", headers=headers), timeout=15) as resp:
                spec = json.loads(resp.read().decode("utf-8"))
            paths = sorted(k.strip("/") for k in (spec.get("paths") or {}).keys() if k.strip("/") and not k.startswith("/rpc/"))
            print(f"Схема [{schema}]: {paths}")
        except Exception as exc:
            print(f"Схема [{schema}]: помилка -> {exc}")

    # Перевіряємо дати у sar_metrics та sar_kpi_events
    for tbl in ("sar_metrics", "sar_kpi_events"):
        try:
            with urlopen(Request(f"{url}/rest/v1/{tbl}?select=*&order=id.desc&limit=5", headers={"apikey": key, "Accept": "application/json"}), timeout=15) as resp:
                rows = json.loads(resp.read().decode("utf-8"))
            print(f"Останні рядки [{tbl}]: {json.dumps(rows, ensure_ascii=False)[:400]}")
        except Exception as exc:
            print(f"Помилка читання [{tbl}]: {exc}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    patch_index_html(root)
    diagnose_supabase_tables()