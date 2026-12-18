# patch_vdm_and_dates.py
from __future__ import annotations

from pathlib import Path


def main() -> None:
    p = Path(__file__).resolve().parent / "index.html"
    src = p.read_text(encoding="utf-8")

    # 1. Вшиваємо дефолт VDM = SUPABASE_CONFIG, якщо поля в Налаштуваннях порожні, та авто-оновлення при зміні
    old_block = """    async function loadLiveVdm() {
      var vUrl = (ui.vdmUrl || '').trim(), vKey = (ui.vdmKey || '').trim(), vJson = (ui.vdmJsonUrl || '').trim();
      if (!vJson && (!vUrl || !vKey)) return;"""

    new_block = """    async function discoverSupabaseTables(cfg, schema) {
      try {
        var base = cfg.url.replace(/\\/+$/, '');
        var h = { apikey: cfg.anonKey, Accept: 'application/openapi+json' };
        if (cfg.anonKey.split('.').length === 3) h.Authorization = 'Bearer ' + cfg.anonKey;
        if (schema && schema !== 'public') h['Accept-Profile'] = schema;
        var resp = await fetch(base + '/rest/v1/', { cache: 'no-store', headers: h });
        if (!resp.ok) return {};
        var spec = await resp.json();
        var defs = spec.definitions || (spec.components && spec.components.schemas) || {};
        var out = {};
        Object.keys(defs).forEach(function (t) {
          var props = defs[t] && defs[t].properties;
          out[t] = props ? Object.keys(props) : [];
        });
        return out;
      } catch (e) { return {}; }
    }

    async function loadLiveVdm() {
      var vUrl = (ui.vdmUrl || SUPABASE_CONFIG.url || '').trim();
      var vKey = (ui.vdmKey || SUPABASE_CONFIG.anonKey || '').trim();
      var vJson = (ui.vdmJsonUrl || '').trim();
      if (!vJson && (!vUrl || !vKey)) return;"""

    assert old_block in src, "Не знайдено loadLiveVdm"
    src = src.replace(old_block, new_block, 1)

    # 2. Розширюємо пошук таблиць VDM (OpenAPI автовиявлення по public, ops_hub, vdm + детальна діагностика)
    old_probe = """          var tbls = ui.vdmTable ? [ui.vdmTable.trim()] : ['v_incidents', 'vessel_incidents', 'incidents', 'damaged_vessels'];
          for (var i = 0; i < tbls.length; i++) {
            try {
              raw = await fetchSupabase({ url: vUrl, anonKey: vKey }, tbls[i] + '?select=*&limit=2000', 'public');
              srcLabel = 'VesselDamageMonitor.' + tbls[i];
              break;
            } catch (e) {}
          }"""

    new_probe = """          var skipKnown = { sar_metrics:1, operating_ports:1, channels_status:1, seaports:1, port_facilities:1, sar_units:1, sar_kpi_events:1, vessel_breakdown:1, convention_vessels:1, v_canal_queues:1, v_ampu_incidents:1, dataport_snapshot:1 };
          var cands = [];
          if (ui.vdmTable && ui.vdmTable.trim()) {
            var vt = ui.vdmTable.trim();
            if (vt.indexOf('.') !== -1) { var sp = vt.split('.'); cands.push({ s: sp[0], t: sp[1] }); }
            else { cands.push({ s: 'public', t: vt }, { s: 'ops_hub', t: vt }, { s: 'vdm', t: vt }); }
          }
          var discoveredAll = [];
          for (var si = 0; si < 3; si++) {
            var sch = ['public', 'ops_hub', 'vdm'][si];
            var defs = await discoverSupabaseTables({ url: vUrl, anonKey: vKey }, sch);
            var list = Object.keys(defs).map(function (t) {
              if (skipKnown[t]) return { s: sch, t: t, score: -100 };
              var cols = (defs[t] || []).map(function (c) { return c.toLowerCase(); });
              var sc = 0, tl = t.toLowerCase();
              if (/(vdm|damage|vessel_inc|ship_inc|attack)/.test(tl)) sc += 5;
              else if (/incident/.test(tl)) sc += 3;
              if (cols.some(function (c) { return /^(vessel_name|ship_name|vessel)$/.test(c); })) sc += 3;
              if (cols.some(function (c) { return /^(incident_date|attack_date|damage_date|event_date)$/.test(c); })) sc += 3;
              if (cols.some(function (c) { return /^(imo|killed|wounded|casualties|weapon|fleet_type)$/.test(c); })) sc += 2;
              return { s: sch, t: t, score: sc };
            }).sort(function (a, b) { return b.score - a.score; });
            list.forEach(function (x) {
              discoveredAll.push(x.s + '.' + x.t);
              if (x.score >= 4) cands.push({ s: x.s, t: x.t });
            });
          }
          ['v_incidents', 'vessel_incidents', 'incidents', 'damaged_vessels', 'vessel_damage_incidents', 'ship_incidents', 'vdm_incidents'].forEach(function (t) {
            cands.push({ s: 'public', t: t }, { s: 'ops_hub', t: t });
          });
          var lastVdmErr = '';
          for (var i = 0; i < cands.length; i++) {
            try {
              var probe = await fetchSupabase({ url: vUrl, anonKey: vKey }, cands[i].t + '?select=*&limit=2000', cands[i].s);
              if (Array.isArray(probe) && probe.length > 0) {
                var keys = Object.keys(probe[0]).map(function (k) { return k.toLowerCase(); });
                if (keys.some(function (k) { return /^(vessel_name|ship_name|vessel|imo|incident_date|attack_date)$/.test(k); }) || (ui.vdmTable && cands[i].t === ui.vdmTable.trim())) {
                  raw = probe;
                  srcLabel = 'VesselDamageMonitor (' + cands[i].s + '.' + cands[i].t + ')';
                  break;
                }
              }
            } catch (e) { lastVdmErr = e.message; }
          }
          if (!raw) {
            state.syncDiagnostics.push({
              table: 'VesselDamageMonitor', ok: false, rows: 0,
              note: (lastVdmErr || 'Таблицю не знайдено') + ' | Доступні в API: ' + (discoveredAll.slice(0, 14).join(', ') || 'немає')
            });
          }"""

    assert old_probe in src, "Не знайдено probe block"
    src = src.replace(old_probe, new_probe, 1)

    # 3. Сортування sar_kpi_events за датою події (щоб 17.12 завжди було перед 14.12) + 36-год вікно актуальності
    old_sar_fetch = "{ table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=sort_order.asc' },"
    new_sar_fetch = "{ table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=id.desc' },"
    src = src.replace(old_sar_fetch, new_sar_fetch, 1)

    old_km = """        byT.sar_kpi_events.forEach(function (ev) {
          var k = ev.kpi_key;
          if (!km[k]) km[k] = { title: ev.kpi_title || k, events: [] };
          km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });
        });"""
    new_km = """        byT.sar_kpi_events.forEach(function (ev) {
          var k = ev.kpi_key;
          if (!km[k]) km[k] = { title: ev.kpi_title || k, events: [] };
          km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });
        });
        Object.keys(km).forEach(function (k) {
          km[k].events.sort(function (a, b) { return (parseKyivEventMs(b.time) || 0) - (parseKyivEventMs(a.time) || 0); });
        });"""
    src = src.replace(old_km, new_km, 1)

    # 36 годин замість 24 годин, щоб ранковий звіт за 17.12 (08:00) не приховувався об 11:15 18.12
    src = src.replace("ageHours <= 24", "ageHours <= 36")
    src = src.replace("(nowMs - ms) <= 24 * 3600 * 1000", "(nowMs - ms) <= 36 * 3600 * 1000")

    # 4. Авто-оновлення при закритті Налаштувань, якщо мінялись поля VDM
    old_dlg = """      dlg.addEventListener('input', function (ev) {
        var k = ev.target.dataset.k; if (!k) return;
        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;
        saveUI();
      });"""
    new_dlg = """      var vdmDirty = false;
      dlg.addEventListener('input', function (ev) {
        var k = ev.target.dataset.k; if (!k) return;
        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;
        if (/^vdm/.test(k)) vdmDirty = true;
        saveUI();
      });
      dlg.addEventListener('close', function () {
        if (vdmDirty) { vdmDirty = false; manualRefresh(); }
      });"""
    assert old_dlg in src, "Не знайдено dlg input"
    src = src.replace(old_dlg, new_dlg, 1)

    p.write_text(src, encoding="utf-8")
    print("OK: index.html оновлено! Тепер VDM автоматично виявляється через OpenAPI, а звіти МПРС відсортовані за датою.")


if __name__ == "__main__":
    main()