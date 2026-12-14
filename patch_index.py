from __future__ import annotations

import re
from pathlib import Path


def replace_slice(src: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    s = src.find(start_marker)
    if s == -1:
        raise RuntimeError(f"Не знайдено початок блоку [{label}]: {start_marker}")
    e = src.find(end_marker, s)
    if e == -1:
        raise RuntimeError(f"Не знайдено кінець блоку [{label}]: {end_marker}")
    return src[:s] + replacement + src[e:]


def sub_once(src: str, pattern: str, replacement: str, label: str) -> str:
    out, n = re.subn(pattern, replacement, src, count=1)
    if n != 1:
        raise RuntimeError(f"Не вдалося застосувати [{label}] (збігів: {n}).")
    return out


def main() -> None:
    target = Path(__file__).resolve().parent / "index.html"
    if not target.exists():
        raise FileNotFoundError(f"Файл не знайдено: {target}")

    raw = target.read_text(encoding="utf-8")
    backup = target.with_suffix(".html.bak")
    if not backup.exists():
        backup.write_text(raw, encoding="utf-8")

    src = raw.replace("\r\n", "\n")

    # 1. CSS
    if ".ext-grid-4" not in src:
        src = sub_once(
            src,
            r"\.modal-dialog,#settings-dialog\{display:flex;flex-direction:column;width:min\([^;]+;",
            ".modal-dialog,#settings-dialog{display:flex;flex-direction:column;width:min(74rem,95vw);max-height:88dvh;",
            "css-modal-width",
        )
        src = sub_once(
            src,
            r"\.modal-toolbar\{[^\n]+\}\n\.field-group\{[^\n]+\}",
            ".modal-toolbar{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:.6rem}.modal-tabs{display:flex;gap:.3rem;flex-wrap:wrap}.tab-btn.active{background:var(--tint);border-color:var(--primary)}\n"
            ".modal-controls-right{display:flex;gap:.6rem;align-items:flex-end;flex-wrap:wrap}\n"
            ".field-group{display:flex;flex-direction:column;gap:.2rem;min-width:12rem}.field-label{font-size:.78rem;color:var(--mut)}",
            "css-modal-controls",
        )
        src = sub_once(
            src,
            r"\.data-table\{[^\n]+\}\n\.detail-grid\{[^\n]+\}",
            ".data-table{width:100%;border-collapse:collapse;font-size:.9rem}.data-table th,.data-table td{text-align:left;padding:.5rem .6rem;border-bottom:1px solid var(--line)}.data-table th{position:sticky;top:-.8rem;background:var(--card);font-size:.8rem;color:var(--mut)}.data-table .num-cell{text-align:right}\n"
            ".data-table tr.total-row td{font-weight:700;background:var(--soft);border-top:2px solid var(--primary)}\n"
            ".detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.8rem;margin-bottom:.8rem}.detail-card{background:var(--soft);border-radius:var(--r);padding:.75rem;display:flex;flex-direction:column;gap:.25rem}",
            "css-table-total",
        )
        src = src.replace(
            ".cards-2,.cards-3,.ext-grid-2,.ext-grid-3{",
            ".cards-2,.cards-3,.ext-grid-2,.ext-grid-3,.ext-grid-4{",
        )
        src = sub_once(
            src,
            r"\.ext-grid-3\{[^\n]+\}\n\.ext-tile\{[^\n]+\}\n\.ext-tile:hover\{[^\n]+\}\n\.ext-lbl\{[^\n]+\}\n\.ext-val\{[^\n]+\}\n\.ext-sub\{[^\n]+\}\n@media\(max-width:1300px\)\{[^\n]+\}",
            ".ext-grid-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.4rem;flex:1;min-height:0}\n"
            ".ext-grid-4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.4rem;flex:1;min-height:0}\n"
            ".ext-tile{display:flex;flex-direction:column;justify-content:space-between;gap:.12rem;background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.38rem .5rem;min-height:0;overflow:hidden}\n"
            ".ext-tile:hover{border-color:var(--primary)}\n"
            ".ext-lbl{font-size:.82rem;font-weight:600;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n"
            ".ext-val{font-size:1.85rem;font-weight:700;line-height:1.05;white-space:nowrap}\n"
            ".ext-sub{font-size:.74rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n"
            "@media(max-width:1300px){.ring{width:3.6rem;height:3.6rem;font-size:.85rem}.sec-stat-num{font-size:2.5rem}.kpi-hero{font-size:2.5rem}#sar-units-ratio{font-size:2rem}.ext-val{font-size:1.5rem}.kpi-period{display:none}}",
            "css-ext-grid4",
        )

    # 2. HTML: блок втрат на 4 плитки (Об'єкти, Судна, Разом, Інциденти)
    if 'id="ext-dmg-total"' not in src:
        dmg_start = '          <div class="ext-grid-3">\n            <button type="button" class="ext-tile" onclick="openDamageRegistryModal(\'attacks\')">'
        dmg_html = (
            '          <div class="ext-grid-4">\n'
            '            <button type="button" class="ext-tile" onclick="openDamageRegistryModal(\'attacks\')">\n'
            '              <span class="ext-lbl">Об’єкти</span>\n'
            '              <span class="ext-val num-error" id="ext-dmg-objects">0</span>\n'
            '              <span class="ext-sub" id="ext-dmg-objects-sub">Δ 0</span>\n'
            '            </button>\n'
            '            <button type="button" class="ext-tile" onclick="openDamageRegistryModal(\'attacks\')">\n'
            '              <span class="ext-lbl">Судна</span>\n'
            '              <span class="ext-val num-amber" id="ext-dmg-vessels">0</span>\n'
            '              <span class="ext-sub" id="ext-dmg-vessels-sub">Δ 0 · постр. 0</span>\n'
            '            </button>\n'
            '            <button type="button" class="ext-tile" onclick="openDamageRegistryModal(\'attacks\')">\n'
            '              <span class="ext-lbl">Разом</span>\n'
            '              <span class="ext-val" id="ext-dmg-total">0</span>\n'
            '              <span class="ext-sub" id="ext-dmg-total-sub">об’єкти+судна</span>\n'
            '            </button>\n'
            '            <button type="button" class="ext-tile" onclick="openDamageRegistryModal(\'incidents\')">\n'
            '              <span class="ext-lbl">Інциденти</span>\n'
            '              <span class="ext-val num-amber" id="ext-dmg-incidents">0</span>\n'
            '              <span class="ext-sub" id="ext-dmg-incidents-sub">порти / ПЗ: 0</span>\n'
            '            </button>\n'
            '          </div>\n'
        )
        src = replace_slice(src, dmg_start, '        </article>\n      </section>', dmg_html, "html-damage-4tiles")

    # 3. HTML: вибір дати/періоду у модалці
    if 'id="modal-period-select"' not in src:
        src = replace_slice(
            src,
            '      <div class="modal-toolbar" id="modal-toolbar" style="display:none;">',
            '      <div class="modal-body" id="modal-body"></div>',
            '      <div class="modal-toolbar" id="modal-toolbar" style="display:none;">\n'
            '        <div class="modal-tabs" id="modal-tabs"></div>\n'
            '        <div class="modal-controls-right">\n'
            '          <div class="field-group" id="modal-period-group" style="display:none;">\n'
            '            <label class="field-label" for="modal-period-select">Дата / Період зрізу</label>\n'
            '            <select class="field-input" id="modal-period-select" onchange="onModalPeriodChange(this.value)"></select>\n'
            '          </div>\n'
            '          <div class="field-group" id="modal-search-group">\n'
            '            <label class="field-label" for="modal-search-input">Пошук за назвою, портом або кодом</label>\n'
            '            <input type="text" class="field-input" id="modal-search-input" placeholder="Введіть запит…" oninput="onModalSearch(this.value)">\n'
            '          </div>\n'
            '        </div>\n'
            '      </div>\n\n',
            "html-modal-period",
        )

    # 4. JS: state + formatSignedDelta
    if "dataportMeta:" not in src:
        src = sub_once(src, r"(ampuIncidents:\s*\[\],)", r"\1\n        dataportMeta: {},", "js-state-meta")
    if "modalPeriod:" not in src:
        src = sub_once(src, r"(modalFilter:\s*'all',)", r"\1\n        modalPeriod: '__latest__',", "js-state-period")
    if "function formatSignedDelta" not in src:
        src = sub_once(
            src,
            r"(function formatSpacedNumber\(num\)\s*\{\n[^\n]*\n\s*\})",
            r"\1\n\n      function formatSignedDelta(num) {\n        var n = Number(num) || 0;\n        return n > 0 ? ('+' + n) : String(n);\n      }",
            "js-signed-delta",
        )
    if "data.dataportMeta" not in src:
        src = sub_once(
            src,
            r"(if \(Array\.isArray\(data\.ampuIncidents\)\) state\.ampuIncidents = data\.ampuIncidents;)",
            r"\1\n        if (data.dataportMeta && typeof data.dataportMeta === 'object') state.dataportMeta = data.dataportMeta;",
            "js-apply-dataset",
        )

    # 5. JS: рендер 3 блоків (тільки останній зріз + автопарсинг Суліни зі звітів Ops-Reporting)
    new_panels_js = """      function classifyCluster(portName, explicitCluster) {
        if (explicitCluster && String(explicitCluster).trim()) return String(explicitCluster).trim();
        var n = String(portName || '').toLowerCase();
        if (/(одес|чорномор|південн)/.test(n)) return 'Велика Одеса';
        if (/(ізмаїл|рені|усть-дунайськ)/.test(n)) return 'Дунайський кластер';
        return 'Інші порти';
      }

      function formatKt(val) {
        var num = Number(val) || 0;
        return num >= 1000 ? formatSpacedNumber(Math.round(num)) : num.toFixed(1);
      }

      function formatIsoToUaDate(iso) {
        if (!iso) return '';
        var s = String(iso).trim();
        var m = s.match(/^(\\d{4})-(\\d{2})-(\\d{2})/);
        if (m) return m[3] + '.' + m[2] + '.' + m[1];
        var mYm = s.match(/^(\\d{4})-(\\d{2})$/);
        if (mYm) return mYm[2] + '.' + mYm[1];
        return s;
      }

      function getUniqueSortedValues(list, getterFn) {
        var map = Object.create(null);
        var out = [];
        for (var i = 0; i < list.length; i++) {
          var v = String(getterFn(list[i]) || '').trim();
          if (v && !map[v]) {
            map[v] = true;
            out.push(v);
          }
        }
        out.sort();
        out.reverse();
        return out;
      }

      function getLatestPeriodInList(list) {
        var vals = getUniqueSortedValues(list, function (x) { return x && (x.period || x.latest_date); });
        return vals.length ? vals[0] : '';
      }

      function getLatestDateInList(list) {
        var vals = getUniqueSortedValues(list, function (x) { return x && (x.report_date || x.attack_date || x.latest_date); });
        return vals.length ? vals[0] : '';
      }

      function getCorridorKey(row) {
        return String((row && (row.report_date || row.period || row.latest_date)) || '').trim();
      }

      function getLatestCorridorRows() {
        var keys = getUniqueSortedValues(state.corridorStats, getCorridorKey);
        if (!keys.length) return { key: '', rows: [] };
        var latestKey = keys[0];
        return {
          key: latestKey,
          rows: state.corridorStats.filter(function (r) { return getCorridorKey(r) === latestKey; })
        };
      }

      function getLatestAmpuIncidents() {
        var dates = getUniqueSortedValues(state.ampuIncidents, function (x) { return x && x.report_date; });
        if (!dates.length) return { date: '', rows: state.ampuIncidents };
        var latestDate = dates[0];
        return {
          date: latestDate,
          rows: state.ampuIncidents.filter(function (x) { return String(x.report_date || '').trim() === latestDate; })
        };
      }

      function parseQueueFromText(text) {
        var s = String(text || '');
        var mTotal = s.match(/черг[аіу]\\D{0,15}(\\d+)/i) || s.match(/очіку\\w*\\D{0,15}(\\d+)/i);
        var mIn = s.match(/(?:вх[іід.]*|заход[уі])\\D{0,12}(\\d+)/i);
        var mOut = s.match(/(?:вих[іід.]*|виход[уі])\\D{0,12}(\\d+)/i);
        var mPass = s.match(/(?:пройш\\w*|прохід)\\D{0,15}(\\d+)/i);
        var qIn = mIn ? Number(mIn[1]) : 0;
        var qOut = mOut ? Number(mOut[1]) : 0;
        var qTot = (qIn + qOut) > 0 ? (qIn + qOut) : (mTotal ? Number(mTotal[1]) : 0);
        return {
          queue_in: qIn,
          queue_out: qOut,
          queue_total: qTot,
          passed_24h: mPass ? Number(mPass[1]) : 0
        };
      }

      function getSulinaAndBystreQueues() {
        var sulina = state.canalQueues.find(function (q) { return q.channel_id === 'sulina' || /сулін/i.test(q.channel_name || ''); }) || null;
        var bystre = state.canalQueues.find(function (q) { return q.channel_id === 'bystre' || /бистре/i.test(q.channel_name || ''); }) || null;

        function enrich(qObj, fallbackId) {
          var ch = state.channels.find(function (c) { return c.id === fallbackId; });
          if (!qObj && !ch) return null;
          var base = Object.assign({}, qObj || {
            channel_id: fallbackId,
            channel_name: ch.name,
            is_open: ch.statusType === 'open',
            status_text: ch.statusLabel,
            max_draft: ch.maxDraft,
            passed_24h: 0,
            queue_in: 0,
            queue_out: 0,
            queue_total: 0,
            queue_note: ch.details || ch.mode
          });
          var reportTxt = (base.reason || '') + ' ' + (base.summary_notes || '') + ' ' + (base.queue_note || '');
          var parsed = parseQueueFromText(reportTxt);
          if (parsed.queue_total > 0) {
            base.queue_in = parsed.queue_in;
            base.queue_out = parsed.queue_out;
            base.queue_total = parsed.queue_total;
          }
          if (parsed.passed_24h > 0) {
            base.passed_24h = parsed.passed_24h;
          }
          return base;
        }

        return {
          sulina: enrich(sulina, 'sulina'),
          bystre: enrich(bystre, 'bystre')
        };
      }

      function renderPortCargoPanel() {
        var latestPeriod = getLatestPeriodInList(state.portCargoStats);
        var rows = latestPeriod
          ? state.portCargoStats.filter(function (r) { return r.period === latestPeriod; })
          : state.portCargoStats;

        var odessa = 0, danube = 0, odessaPorts = Object.create(null), danubePorts = Object.create(null);
        rows.forEach(function (r) {
          var cl = classifyCluster(r.port_name, r.cluster_name);
          var v = Number(r.total_kt) || 0;
          if (cl === 'Велика Одеса') { odessa += v; odessaPorts[r.port_name] = true; }
          else if (cl === 'Дунайський кластер') { danube += v; danubePorts[r.port_name] = true; }
        });

        var latestDate = getLatestDateInList(rows) || (state.dataportMeta && state.dataportMeta.cargoLatestDate) || latestPeriod;
        var periodLabel = latestDate
          ? ('DataPort · актуально на ' + formatIsoToUaDate(latestDate) + (latestPeriod && latestDate !== latestPeriod ? ' (' + formatIsoToUaDate(latestPeriod) + ')' : ''))
          : 'DataPort · Очікування синхронізації';

        setText('ext-cargo-period', periodLabel);
        setText('ext-cargo-odessa', formatKt(odessa));
        setText('ext-cargo-danube', formatKt(danube));
        setText('ext-cargo-odessa-sub', 'тис. т · портів: ' + (Object.keys(odessaPorts).length || 3));
        setText('ext-cargo-danube-sub', 'тис. т · портів: ' + (Object.keys(danubePorts).length || 3));
        updateRatioBar('ext-cargo-bar', [odessa, danube]);
      }

      function renderVesselCallsPanel() {
        var latestCallsPeriod = getLatestPeriodInList(state.vesselCallsByPort);
        var latestCallsRows = latestCallsPeriod
          ? state.vesselCallsByPort.filter(function (r) { return r.period === latestCallsPeriod; })
          : state.vesselCallsByPort;

        var portCallsTotal = 0, callsOdessa = 0, callsDanube = 0;
        latestCallsRows.forEach(function (r) {
          var cnt = Number(r.vessels_count || r.calls_count || r.vessels || 0) || 0;
          var cl = classifyCluster(r.port_name, r.cluster_name);
          portCallsTotal += cnt;
          if (cl === 'Велика Одеса') callsOdessa += cnt;
          else if (cl === 'Дунайський кластер') callsDanube += cnt;
        });

        var callsDate = getLatestDateInList(latestCallsRows) || (state.dataportMeta && state.dataportMeta.callsLatestDate) || latestCallsPeriod;

        var latestCorr = getLatestCorridorRows();
        var corrVessels = latestCorr.rows.reduce(function (acc, r) {
          return acc + (Number(r.vessels_count || r.vessels || 0) || 0);
        }, 0);
        var corrKt = latestCorr.rows.reduce(function (acc, r) {
          return acc + (Number(r.total_kt || r.total_volume || 0) || 0);
        }, 0);
        var corrDate = latestCorr.key || (state.dataportMeta && state.dataportMeta.corridorLatestDate) || '';

        var q = getSulinaAndBystreQueues();
        var sulinaQ = q.sulina ? (Number(q.sulina.queue_total) || ((Number(q.sulina.queue_in) || 0) + (Number(q.sulina.queue_out) || 0))) : 0;
        var bystrePass = q.bystre ? (Number(q.bystre.passed_24h) || 0) : 0;
        var canalDate = (q.sulina && q.sulina.report_date) || (q.bystre && q.bystre.report_date) || '';

        var subParts = [];
        if (callsDate) subParts.push('Порти: на ' + formatIsoToUaDate(callsDate));
        if (corrDate) subParts.push('Коридор: на ' + formatIsoToUaDate(corrDate));
        if (canalDate) subParts.push('Канали: на ' + formatIsoToUaDate(canalDate));
        setText('ext-calls-sub', subParts.length ? subParts.join(' · ') : 'Порти · Коридор · Суліна / Бистре');

        setText('ext-calls-ports', formatSpacedNumber(portCallsTotal));
        setText('ext-calls-ports-sub', callsDate
          ? ('на ' + formatIsoToUaDate(callsDate) + ' · В.О: ' + callsOdessa + ' / Дун: ' + callsDanube)
          : 'DataPort (очікування)');
        setText('ext-calls-corridor', formatSpacedNumber(corrVessels));
        setText('ext-calls-corridor-sub', formatKt(corrKt) + ' тис. т' + (corrDate ? ' · на ' + formatIsoToUaDate(corrDate) : ''));
        setText('ext-sulina-queue', String(sulinaQ));
        setText('ext-canals-sub', 'Бистре: ' + bystrePass + ' суден' + (canalDate ? ' · ' + formatIsoToUaDate(canalDate) : ''));
      }

      function renderDamagePanel() {
        var atk = state.attacksLatest || {};
        var objTot = Number(atk.objects_damaged != null ? atk.objects_damaged : atk.objects_total) || 0;
        var objDlt = Number(atk.delta_objects != null ? atk.delta_objects : atk.objects_delta) || 0;
        var vesTot = Number(atk.vessels_damaged != null ? atk.vessels_damaged : atk.vessels_total) || 0;
        var vesDlt = Number(atk.delta_vessels != null ? atk.delta_vessels : atk.vessels_delta) || 0;
        var casTot = Number(atk.casualties != null ? atk.casualties : atk.casualties_total) || 0;
        var sumTot = objTot + vesTot;
        var sumDlt = objDlt + vesDlt;

        var latestInc = getLatestAmpuIncidents();
        var incCnt = latestInc.rows.length;
        var inactiveFac = state.portFacilities.filter(function (f) { return f.status === 'inactive'; }).length;

        var atkDate = atk.attack_date || atk.event_date || (state.dataportMeta && state.dataportMeta.attacksLatestDate) || '';
        var incDate = latestInc.date || '';

        setText('ext-damage-sub',
          'Атаки (DataPort): ' + (atkDate ? 'на ' + formatIsoToUaDate(atkDate) : 'немає зрізу') +
          ' · АМПУ: ' + (incDate ? 'на ' + formatIsoToUaDate(incDate) : 'немає нових')
        );
        setText('ext-dmg-objects', formatSpacedNumber(objTot));
        setText('ext-dmg-objects-sub', 'Δ ' + formatSignedDelta(objDlt) + (atkDate ? ' · ' + formatIsoToUaDate(atkDate) : ''));
        setText('ext-dmg-vessels', formatSpacedNumber(vesTot));
        setText('ext-dmg-vessels-sub', 'Δ ' + formatSignedDelta(vesDlt) + ' · постр. ' + casTot);
        setText('ext-dmg-total', formatSpacedNumber(sumTot));
        setText('ext-dmg-total-sub', 'Δ ' + formatSignedDelta(sumDlt) + ' · об’єкти+судна');
        setText('ext-dmg-incidents', formatSpacedNumber(incCnt));
        setText('ext-dmg-incidents-sub', 'порти: ' + incCnt + ' · ПЗ: ' + inactiveFac);
      }

"""
    src = replace_slice(
        src,
        "      function classifyCluster(portName, explicitCluster) {",
        "      function renderAll(recordTrends) {",
        new_panels_js,
        "js-panels",
    )

    # 6. JS: showModalShell, onModalPeriodChange, populatePeriodSelect, renderTableOrEmpty
    src = replace_slice(
        src,
        "      function showModalShell(",
        "      function closeModal() {",
        "      function showModalShell(title, subtitle, showToolbar, showPeriod) {\n"
        "        var backdrop = $('modal-backdrop');\n"
        "        var toolbar = $('modal-toolbar');\n"
        "        var periodGroup = $('modal-period-group');\n"
        "        var searchInput = $('modal-search-input');\n"
        "        setText('modal-title', title);\n"
        "        setText('modal-subtitle', subtitle);\n"
        "        if (toolbar) toolbar.style.display = showToolbar ? 'flex' : 'none';\n"
        "        if (periodGroup) periodGroup.style.display = showPeriod ? 'flex' : 'none';\n"
        "        if (searchInput) searchInput.value = state.modalSearch;\n"
        "        if (backdrop) backdrop.classList.add('open');\n"
        "      }\n\n",
        "js-showModalShell",
    )

    src = replace_slice(
        src,
        "      function onModalSearch(val) {",
        "      function matchesQuery(",
        "      function onModalSearch(val) {\n"
        "        state.modalSearch = (val || '').trim().toLowerCase();\n"
        "        renderActiveModalBody();\n"
        "      }\n\n"
        "      function onModalPeriodChange(val) {\n"
        "        state.modalPeriod = val || '__latest__';\n"
        "        renderActiveModalBody();\n"
        "      }\n\n"
        "      function populatePeriodSelect(values, allowAllLabel) {\n"
        "        var sel = $('modal-period-select');\n"
        "        var grp = $('modal-period-group');\n"
        "        if (!sel || !grp) return '';\n"
        "        if (!values || values.length === 0) {\n"
        "          grp.style.display = 'none';\n"
        "          return '';\n"
        "        }\n"
        "        grp.style.display = 'flex';\n"
        "        var latestVal = values[0];\n"
        "        var opts = '<option value=\"__latest__\">Остання: ' + escapeHtml(formatIsoToUaDate(latestVal)) + '</option>';\n"
        "        for (var i = 0; i < values.length; i++) {\n"
        "          opts += '<option value=\"' + escapeHtml(values[i]) + '\">' + escapeHtml(formatIsoToUaDate(values[i])) + '</option>';\n"
        "        }\n"
        "        if (allowAllLabel) {\n"
        "          opts += '<option value=\"__all__\">' + escapeHtml(allowAllLabel) + '</option>';\n"
        "        }\n"
        "        sel.innerHTML = opts;\n"
        "        var desired = state.modalPeriod || '__latest__';\n"
        "        if (desired !== '__latest__' && desired !== '__all__' && values.indexOf(desired) === -1) {\n"
        "          desired = '__latest__';\n"
        "          state.modalPeriod = '__latest__';\n"
        "        }\n"
        "        sel.value = desired;\n"
        "        return desired === '__latest__' ? latestVal : desired;\n"
        "      }\n\n",
        "js-period-helpers",
    )

    src = replace_slice(
        src,
        "      function renderTableOrEmpty(",
        "      function buildDiagStatusRows(",
        "      function renderTableOrEmpty(headersHtml, rowsHtml, emptyTitle, emptyDesc, prefixHtml) {\n"
        "        var bodyEl = $('modal-body');\n"
        "        if (!bodyEl) return;\n"
        "        var headBlock = prefixHtml || '';\n"
        "        if (!rowsHtml) {\n"
        "          bodyEl.innerHTML = headBlock + '<div class=\"empty-state\"><strong>' + escapeHtml(emptyTitle) + '</strong><span>' + escapeHtml(emptyDesc) + '</span></div>';\n"
        "          return;\n"
        "        }\n"
        "        bodyEl.innerHTML = headBlock + '<table class=\"data-table\"><thead><tr>' + headersHtml + '</tr></thead><tbody>' + rowsHtml + '</tbody></table>';\n"
        "      }\n\n",
        "js-renderTableOrEmpty",
    )

    # 7. JS: модалки openCargoStatsModal .. renderExtModalBody
    new_modals_js = """      function openCargoStatsModal(clusterFilter) {
        state.modalMode = 'ext_cargo';
        state.modalFilter = clusterFilter || 'all';
        state.modalPeriod = '__latest__';
        state.modalSearch = '';
        var latestDate = getLatestDateInList(state.portCargoStats) || (state.dataportMeta && state.dataportMeta.cargoLatestDate) || getLatestPeriodInList(state.portCargoStats);
        showModalShell(
          'Портова статистика (перевалка) — Велика Одеса та Дунай',
          'Зведення DataPort по кластерах, портах та напрямках (тис. т)' + (latestDate ? ' · актуально на ' + formatIsoToUaDate(latestDate) : ''),
          true,
          true
        );
        renderExtModalBody();
      }

      function openVesselCallsModal(tabKey) {
        state.modalMode = 'ext_calls';
        state.modalFilter = tabKey || 'ports';
        state.modalPeriod = '__latest__';
        state.modalSearch = '';
        var callsDate = getLatestDateInList(state.vesselCallsByPort) || (state.dataportMeta && state.dataportMeta.callsLatestDate) || getLatestPeriodInList(state.vesselCallsByPort);
        showModalShell(
          'Суднозаходи, Морський коридор, Суліна (+черги) та Бистре',
          'Оперативна та статистична аналітика руху суден (за замовчуванням — останній зріз)' + (callsDate ? ' · порти на ' + formatIsoToUaDate(callsDate) : ''),
          true,
          true
        );
        renderExtModalBody();
      }

      function openDamageRegistryModal(tabKey) {
        state.modalMode = 'ext_damage';
        state.modalFilter = tabKey || 'attacks';
        state.modalPeriod = '__latest__';
        state.modalSearch = '';
        var atkDate = (state.attacksLatest && (state.attacksLatest.attack_date || state.attacksLatest.event_date)) || (state.dataportMeta && state.dataportMeta.attacksLatestDate) || '';
        showModalShell(
          'Знищена та пошкоджена інфраструктура й судна',
          'Атаки (DataPort' + (atkDate ? ' на ' + formatIsoToUaDate(atkDate) : '') + ') · Інциденти по портах (АМПУ) · Портові засоби (ISPS)',
          true,
          true
        );
        renderExtModalBody();
      }

      function renderExtModalBody() {
        var q = state.modalSearch;
        var stamp = getSyncStamp();

        if (state.modalMode === 'ext_cargo') {
          renderTabs([
            { key: 'all', label: 'Усі порти' },
            { key: 'great_odessa', label: 'Велика Одеса' },
            { key: 'danube', label: 'Дунайський кластер' }
          ]);
          var periods = getUniqueSortedValues(state.portCargoStats, function (r) { return r.period; });
          var activePeriod = populatePeriodSelect(periods, 'Усі періоди (історія)');

          var filtered = state.portCargoStats.filter(function (r) {
            var okPer = !activePeriod || activePeriod === '__all__' || r.period === activePeriod;
            var cl = classifyCluster(r.port_name, r.cluster_name);
            var okCl = state.modalFilter === 'all' ||
              (state.modalFilter === 'great_odessa' && cl === 'Велика Одеса') ||
              (state.modalFilter === 'danube' && cl === 'Дунайський кластер');
            return okPer && okCl && matchesQuery([r.port_name, cl, r.period, r.latest_date], q);
          });

          var sumTot = 0, sumExp = 0, sumImp = 0, sumGrain = 0, sumPrev = 0;
          var rows = filtered.map(function (r) {
            var cl = classifyCluster(r.port_name, r.cluster_name);
            sumTot += Number(r.total_kt) || 0;
            sumExp += Number(r.export_kt) || 0;
            sumImp += Number(r.import_kt) || 0;
            sumGrain += Number(r.grain_kt) || 0;
            sumPrev += Number(r.prev_year_kt) || 0;
            var pLabel = r.latest_date ? (formatIsoToUaDate(r.period) + ' (на ' + formatIsoToUaDate(r.latest_date) + ')') : formatIsoToUaDate(r.period || '—');
            return '<tr>' +
              '<td style="white-space:nowrap;">' + escapeHtml(pLabel) + '</td>' +
              '<td><strong>' + escapeHtml(r.port_name) + '</strong></td>' +
              '<td>' + escapeHtml(cl) + '</td>' +
              '<td class="num-cell"><strong>' + formatKt(r.total_kt) + '</strong></td>' +
              '<td class="num-cell">' + formatKt(r.export_kt) + '</td>' +
              '<td class="num-cell">' + formatKt(r.import_kt) + '</td>' +
              '<td class="num-cell">' + formatKt(r.grain_kt) + '</td>' +
              '<td class="num-cell">' + formatKt(r.prev_year_kt) + '</td>' +
            '</tr>';
          }).join('');

          if (filtered.length > 0) {
            rows += '<tr class="total-row">' +
              '<td colspan="3">Разом за вибіркою (' + filtered.length + ' рядків)</td>' +
              '<td class="num-cell">' + formatKt(sumTot) + '</td>' +
              '<td class="num-cell">' + formatKt(sumExp) + '</td>' +
              '<td class="num-cell">' + formatKt(sumImp) + '</td>' +
              '<td class="num-cell">' + formatKt(sumGrain) + '</td>' +
              '<td class="num-cell">' + formatKt(sumPrev) + '</td>' +
            '</tr>';
          }

          renderTableOrEmpty(
            '<th>Період</th><th>Порт</th><th>Кластер</th><th class="num-cell">Всього, тис. т</th><th class="num-cell">Експорт</th><th class="num-cell">Імпорт</th><th class="num-cell">Зернові</th><th class="num-cell">Мин. рік</th>',
            rows,
            'Немає даних перевалки',
            'Оберіть інший період або запустіть sync_script.py.'
          );
          setText('modal-footer-left', 'Період: ' + (activePeriod === '__all__' ? 'Усі' : formatIsoToUaDate(activePeriod)) + ' · Записів: ' + filtered.length);
          setText('modal-footer-right', 'DataPort · Оновлено: ' + stamp);
          return;
        }

        if (state.modalMode === 'ext_calls') {
          var callsPerCount = getUniqueSortedValues(state.vesselCallsByPort, function (r) { return r.period; });
          var latestCallsP = callsPerCount[0] || '';
          var latestCallsRows = latestCallsP ? state.vesselCallsByPort.filter(function (r) { return r.period === latestCallsP; }) : state.vesselCallsByPort;
          var latestCorr = getLatestCorridorRows();

          renderTabs([
            { key: 'ports', label: 'Суднозаходи по портах (' + latestCallsRows.length + ')' },
            { key: 'corridor', label: 'Морський коридор (' + latestCorr.rows.length + ')' },
            { key: 'canals', label: 'Суліна (черги) · Бистре · Канали' }
          ]);

          if (state.modalFilter === 'ports') {
            var activePer = populatePeriodSelect(callsPerCount, 'Усі періоди (історія)');
            var fPorts = state.vesselCallsByPort.filter(function (r) {
              var okPer = !activePer || activePer === '__all__' || r.period === activePer;
              return okPer && matchesQuery([r.port_name, r.period, r.latest_date], q);
            });
            var sumCalls = 0;
            var pRows = fPorts.map(function (r) {
              var cnt = Number(r.vessels_count || r.calls_count || r.vessels || 0) || 0;
              sumCalls += cnt;
              var dStr = r.latest_date ? (formatIsoToUaDate(r.period) + ' (на ' + formatIsoToUaDate(r.latest_date) + ')') : formatIsoToUaDate(r.period || r.report_date || '—');
              return '<tr>' +
                '<td style="white-space:nowrap;">' + escapeHtml(dStr) + '</td>' +
                '<td><strong>' + escapeHtml(r.port_name) + '</strong></td>' +
                '<td>' + escapeHtml(classifyCluster(r.port_name, r.cluster_name)) + '</td>' +
                '<td class="num-cell"><strong>' + escapeHtml(cnt) + '</strong></td>' +
              '</tr>';
            }).join('');
            if (fPorts.length > 0) {
              pRows += '<tr class="total-row"><td colspan="3">Разом суднозаходів</td><td class="num-cell">' + formatSpacedNumber(sumCalls) + '</td></tr>';
            }
            renderTableOrEmpty('<th>Період</th><th>Порт</th><th>Кластер</th><th class="num-cell">Суднозаходів</th>', pRows, 'Немає записів по суднозаходах', 'Очікування синхронізації DataPort (v_port_vessels).');
            setText('modal-footer-left', 'Період: ' + (activePer === '__all__' ? 'Усі' : formatIsoToUaDate(activePer)) + ' · Записів: ' + fPorts.length);
          } else if (state.modalFilter === 'corridor') {
            var corrDates = getUniqueSortedValues(state.corridorStats, getCorridorKey);
            var activeCorrDate = populatePeriodSelect(corrDates, null);
            var fCorr = state.corridorStats.filter(function (r) {
              var okD = !activeCorrDate || getCorridorKey(r) === activeCorrDate;
              return okD && matchesQuery([r.port_name, r.report_date, r.period], q);
            });
            var sVes = 0, sTot = 0, sGr = 0, sNgr = 0;
            var cRows = fCorr.map(function (r) {
              var ves = Number(r.vessels_count || 0) || 0;
              var tot = Number(r.total_kt || 0) || 0;
              var gr = Number(r.grain_kt || 0) || 0;
              var ngr = Number(r.non_grain_kt != null ? r.non_grain_kt : Math.max(0, tot - gr)) || 0;
              sVes += ves; sTot += tot; sGr += gr; sNgr += ngr;
              return '<tr>' +
                '<td><strong>' + escapeHtml(r.port_name) + '</strong></td>' +
                '<td style="white-space:nowrap;">' + escapeHtml(formatIsoToUaDate(getCorridorKey(r) || '—')) + '</td>' +
                '<td class="num-cell"><strong>' + formatSpacedNumber(ves) + '</strong></td>' +
                '<td class="num-cell"><strong>' + formatKt(tot) + '</strong></td>' +
                '<td class="num-cell">' + formatKt(gr) + '</td>' +
                '<td class="num-cell">' + formatKt(ngr) + '</td>' +
              '</tr>';
            }).join('');
            if (fCorr.length > 0) {
              cRows += '<tr class="total-row">' +
                '<td colspan="2">Разом на ' + escapeHtml(formatIsoToUaDate(activeCorrDate)) + '</td>' +
                '<td class="num-cell">' + formatSpacedNumber(sVes) + '</td>' +
                '<td class="num-cell">' + formatKt(sTot) + '</td>' +
                '<td class="num-cell">' + formatKt(sGr) + '</td>' +
                '<td class="num-cell">' + formatKt(sNgr) + '</td>' +
              '</tr>';
            }
            renderTableOrEmpty('<th>Порт (Коридор)</th><th>Дата зрізу</th><th class="num-cell">Суден</th><th class="num-cell">Всього, тис. т</th><th class="num-cell">Зерно, тис. т</th><th class="num-cell">Незернові, тис. т</th>', cRows, 'Немає даних коридором', 'Оновіть дані через sync_script.py.');
            setText('modal-footer-left', 'Зріз на: ' + formatIsoToUaDate(activeCorrDate) + ' · Портів: ' + fCorr.length);
          } else {
            populatePeriodSelect([], null);
            var qInfo = getSulinaAndBystreQueues();
            var list = state.canalQueues.length ? state.canalQueues.map(function (c) {
              if (c.channel_id === 'sulina' && qInfo.sulina) return qInfo.sulina;
              if (c.channel_id === 'bystre' && qInfo.bystre) return qInfo.bystre;
              return c;
            }) : state.channels.map(function (c) {
              return { channel_name: c.name, is_open: c.statusType === 'open', status_text: c.statusLabel, max_draft: c.maxDraft, passed_24h: 0, queue_in: 0, queue_out: 0, queue_total: 0, queue_note: c.details || c.mode };
            });
            var fCan = list.filter(function (c) { return matchesQuery([c.channel_name, c.status_text, c.queue_note, c.reason], q); });
            var qRows = fCan.map(function (c) {
              var bCls = c.is_open ? 'badge-sage' : 'badge-error';
              return '<tr>' +
                '<td><strong>' + escapeHtml(c.channel_name) + '</strong></td>' +
                '<td><span class="badge ' + bCls + '">' + escapeHtml(c.status_text || (c.is_open ? 'Відкрито' : 'Закрито')) + '</span></td>' +
                '<td class="num-cell">' + escapeHtml(c.passed_24h || 0) + '</td>' +
                '<td class="num-cell">' + escapeHtml(c.queue_in || 0) + ' / ' + escapeHtml(c.queue_out || 0) + '</td>' +
                '<td class="num-cell"><strong>' + escapeHtml(c.queue_total || 0) + '</strong></td>' +
                '<td style="font-size:var(--label-size);color:var(--mut);">' + escapeHtml(c.reason || c.queue_note || '—') + '</td>' +
              '</tr>';
            }).join('');
            var noteBox = '<div class="detail-card"><span class="field-label">Автоматичне оновлення черги по Суліні та Бистрому зі звітів</span><span style="font-size:.85rem;">Дані оновлюються автоматично з останнього бюлетеня АМПУ в <code>Ops-Reporting</code> (якщо в описі каналу зазначено кількість суден на вхід/вихід/прохід, напр. «очікують заходу: 8, виходу: 5, пройшло: 11»).</span></div>';
            renderTableOrEmpty('<th>Канал / Шлях</th><th>Статус</th><th class="num-cell">Прохід (24г)</th><th class="num-cell">Черга (вх/вих)</th><th class="num-cell">Черга всього</th><th>Деталі з бюлетеня</th>', qRows, 'Немає даних по каналах', 'Заповніть ops_hub.channel_queues.', noteBox);
            setText('modal-footer-left', 'Каналів: ' + fCan.length);
          }
          setText('modal-footer-right', 'Оновлено: ' + stamp);
          return;
        }

        if (state.modalMode === 'ext_damage') {
          var latestIncInfo = getLatestAmpuIncidents();
          var inactiveFac = state.portFacilities.filter(function (f) { return f.status === 'inactive'; });
          renderTabs([
            { key: 'attacks', label: 'Атаки · DataPort (' + state.attacksRecent.length + ')' },
            { key: 'incidents', label: 'Інциденти по портах · АМПУ (' + latestIncInfo.rows.length + ')' },
            { key: 'isps_inactive', label: 'По портових засобах · ISPS (' + inactiveFac.length + ')' }
          ]);

          if (state.modalFilter === 'attacks') {
            var atkDates = getUniqueSortedValues(state.attacksRecent, function (a) { return a.attack_date || a.event_date; });
            var activeAtkDate = populatePeriodSelect(atkDates, 'Усі дати (динаміка)');

            var fAtk = state.attacksRecent.filter(function (a) {
              var dt = String(a.attack_date || a.event_date || '');
              var okD = !activeAtkDate || activeAtkDate === '__all__' || dt === activeAtkDate;
              return okD && matchesQuery([dt], q);
            });

            var headAtk = fAtk[0] || state.attacksLatest || {};
            var hObj = Number(headAtk.objects_damaged != null ? headAtk.objects_damaged : headAtk.objects_total) || 0;
            var hObjD = Number(headAtk.delta_objects != null ? headAtk.delta_objects : headAtk.objects_delta) || 0;
            var hVes = Number(headAtk.vessels_damaged != null ? headAtk.vessels_damaged : headAtk.vessels_total) || 0;
            var hVesD = Number(headAtk.delta_vessels != null ? headAtk.delta_vessels : headAtk.vessels_delta) || 0;
            var hCas = Number(headAtk.casualties != null ? headAtk.casualties : headAtk.casualties_total) || 0;
            var hCasD = Number(headAtk.delta_casualties != null ? headAtk.delta_casualties : headAtk.casualties_delta) || 0;
            var hSum = hObj + hVes;
            var hSumD = hObjD + hVesD;

            var summaryHtml = '<div class="detail-grid">' +
              '<div class="detail-card"><span class="field-label">Пошкоджено об’єктів</span><strong style="font-size:1.35rem;color:var(--error);">' + formatSpacedNumber(hObj) + '</strong><span class="field-label">Δ ' + formatSignedDelta(hObjD) + '</span></div>' +
              '<div class="detail-card"><span class="field-label">Пошкоджено суден</span><strong style="font-size:1.35rem;color:var(--warning);">' + formatSpacedNumber(hVes) + '</strong><span class="field-label">Δ ' + formatSignedDelta(hVesD) + '</span></div>' +
              '<div class="detail-card"><span class="field-label">Сумарно (об’єкти + судна)</span><strong style="font-size:1.35rem;">' + formatSpacedNumber(hSum) + '</strong><span class="field-label">Δ ' + formatSignedDelta(hSumD) + '</span></div>' +
              '<div class="detail-card"><span class="field-label">Постраждалі особи</span><strong style="font-size:1.35rem;">' + formatSpacedNumber(hCas) + '</strong><span class="field-label">Δ ' + formatSignedDelta(hCasD) + '</span></div>' +
            '</div>';

            var aRows = fAtk.map(function (a) {
              var dt = a.attack_date || a.event_date;
              var od = Number(a.objects_damaged != null ? a.objects_damaged : a.objects_total) || 0;
              var dod = Number(a.delta_objects != null ? a.delta_objects : a.objects_delta) || 0;
              var vd = Number(a.vessels_damaged != null ? a.vessels_damaged : a.vessels_total) || 0;
              var dvd = Number(a.delta_vessels != null ? a.delta_vessels : a.vessels_delta) || 0;
              var cas = Number(a.casualties != null ? a.casualties : a.casualties_total) || 0;
              var tot = od + vd;
              return '<tr>' +
                '<td><strong>' + escapeHtml(formatIsoToUaDate(dt)) + '</strong></td>' +
                '<td class="num-cell">' + formatSpacedNumber(od) + '</td>' +
                '<td class="num-cell">' + formatSignedDelta(dod) + '</td>' +
                '<td class="num-cell">' + formatSpacedNumber(vd) + '</td>' +
                '<td class="num-cell">' + formatSignedDelta(dvd) + '</td>' +
                '<td class="num-cell"><strong>' + formatSpacedNumber(tot) + '</strong></td>' +
                '<td class="num-cell">' + formatSpacedNumber(cas) + '</td>' +
              '</tr>';
            }).join('');

            renderTableOrEmpty(
              '<th>Дата</th><th class="num-cell">Об’єкти</th><th class="num-cell">Δ Об’єкти</th><th class="num-cell">Судна</th><th class="num-cell">Δ Судна</th><th class="num-cell">Разом</th><th class="num-cell">Постраждалі</th>',
              aRows,
              'Немає записів аркуша «Атаки»',
              'Очікування синхронізації DataPort (fact_corridors_attacks).',
              summaryHtml
            );
            setText('modal-footer-left', 'Дата: ' + (activeAtkDate === '__all__' ? 'Усі (' + fAtk.length + ')' : formatIsoToUaDate(activeAtkDate)));
          } else if (state.modalFilter === 'incidents') {
            var incDates = getUniqueSortedValues(state.ampuIncidents, function (x) { return x.report_date; });
            var activeIncDate = populatePeriodSelect(incDates, 'Усі дати (історія)');
            var fInc = state.ampuIncidents.filter(function (x) {
              var okD = !activeIncDate || activeIncDate === '__all__' || String(x.report_date || '') === activeIncDate;
              return okD && matchesQuery([x.port_or_area, x.description, x.category, x.report_date], q);
            });
            var iRows = fInc.map(function (x) {
              return '<tr>' +
                '<td style="white-space:nowrap;">' + escapeHtml(formatIsoToUaDate(x.report_date) + (x.incident_time ? ' · ' + x.incident_time : '')) + '</td>' +
                '<td><strong>' + escapeHtml(x.port_or_area) + '</strong></td>' +
                '<td><span class="badge ' + (x.severity === 'high' ? 'badge-error' : 'badge-amber') + '">' + escapeHtml(x.severity) + '</span></td>' +
                '<td>' + escapeHtml(x.description) + '</td>' +
                '<td style="color:var(--ok);">' + escapeHtml(x.resolution || '—') + '</td>' +
              '</tr>';
            }).join('');
            renderTableOrEmpty('<th>Дата / Час</th><th>Порт / Район</th><th>Рівень</th><th>Опис</th><th>Реакція</th>', iRows, 'Інцидентів за обрану дату не зафіксовано', 'Спробуйте обрати іншу дату бюлетеня АМПУ.');
            setText('modal-footer-left', 'Дата АМПУ: ' + (activeIncDate === '__all__' ? 'Усі' : formatIsoToUaDate(activeIncDate)) + ' · Подій: ' + fInc.length);
          } else {
            populatePeriodSelect([], null);
            var fIsps = inactiveFac.filter(function (f) { return matchesQuery([f.name, f.port, f.id], q); });
            var fRows = fIsps.map(function (f) {
              return '<tr>' +
                '<td>' + escapeHtml(f.id) + '</td>' +
                '<td><strong>' + escapeHtml(f.name) + '</strong></td>' +
                '<td>' + escapeHtml(f.port) + '</td>' +
                '<td><span class="badge badge-muted">' + escapeHtml(f.statusLabel) + '</span></td>' +
                '<td><span class="badge badge-error">' + escapeHtml(f.planLabel) + '</span></td>' +
              '</tr>';
            }).join('');
            renderTableOrEmpty('<th>ID</th><th>Портовий засіб (ISPS)</th><th>Порт</th><th>Статус</th><th>План охорони</th>', fRows, 'Неактивних ПЗ немає', 'Усі портові засоби активні.');
            setText('modal-footer-left', 'Неактивних портових засобів: ' + fIsps.length);
          }
          setText('modal-footer-right', 'Оновлено: ' + stamp);
        }
      }

"""
    src = replace_slice(
        src,
        "      function openCargoStatsModal(clusterFilter) {",
        "      function renderActiveModalBody() {",
        new_modals_js,
        "js-modals",
    )

    # 8. JS: скидання періоду при переключенні вкладок + експорт onModalPeriodChange
    src = sub_once(
        src,
        r"(state\.modalFilter = btn\.getAttribute\('data-filter'\);\s*)(?:state\.modalPeriod = '__latest__';\s*)?(renderActiveModalBody\(\);)",
        r"\1state.modalPeriod = '__latest__';\n              \2",
        "js-tab-reset-period",
    )
    if "window.onModalPeriodChange" not in src:
        src = sub_once(
            src,
            r"window\.onModalSearch = onModalSearch;",
            "window.onModalSearch = onModalSearch;\n      window.onModalPeriodChange = onModalPeriodChange;",
            "js-export-period",
        )

    target.write_text(src, encoding="utf-8")
    print("OK: index.html успішно оновлено! Резервна копія: index.html.bak")


if __name__ == "__main__":
    main()
