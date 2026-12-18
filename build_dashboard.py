from __future__ import annotations

import json
import re
from pathlib import Path

INDEX_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="uk" data-mode="light" data-sql="0">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="artifact-type" content="dashboard">
  <meta name="design-style" content="executive-bridge">
  <title>Оперативний дашборд — МІВТ / ДМВВТ</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
:root{
  --us:1;--fit:1;--r:.5rem;
  --bg:#e8edf2;--card:#fff;--soft:#f4f7fa;--ink:#0f2136;--mut:#4f6277;--line:#cfd9e4;
  --primary:#245482;--ok:#146c49;--warning:#935307;--error:#b02834;
  --head:color-mix(in srgb,var(--primary) 54%,#0a1929);
  --tint:color-mix(in srgb,var(--primary) 9%,var(--card));
  color-scheme:light;
}
:root[data-tone=warm]{--bg:#efece6;--soft:#f7f5f0;--line:#dad3c8}
:root[data-tone=neutral]{--bg:#eceeef;--soft:#f6f7f8;--line:#d5d8dc}
:root[data-mode=dark]{
  --bg:#0c141d;--card:#14202c;--soft:#1a2938;--ink:#ecf2f8;--mut:#9eb2c6;--line:#2a3c4f;
  --ok:#52c897;--warning:#ebb254;--error:#f38087;--head:#0a1521;
  color-scheme:dark;
}
*{box-sizing:border-box;min-width:0}
html{font-size:calc(clamp(10.5px,min(.83vw,1.68vh),22px)*var(--us)*var(--fit))}
body{margin:0;background:var(--bg);color:var(--ink);font:400 .95rem/1.28 'IBM Plex Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer;text-align:left}
:focus-visible{outline:2px solid var(--primary);outline-offset:1px}
svg.i{width:1em;height:1em;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
h1,h2,h3,p{margin:0}

.dashboard-shell{height:100dvh;display:flex;flex-direction:column;gap:.5rem;padding:0 .85rem .6rem;overflow:hidden}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:.6rem;background:var(--head);color:#fff;margin:0 -.85rem;padding:.5rem .85rem}
.topbar-left{display:flex;align-items:center;gap:.65rem;min-width:0}
.ministry-emblem{display:grid;place-items:center;width:2.5rem;height:2.5rem;border-radius:var(--r);background:rgba(255,255,255,.12);color:#fff;flex-shrink:0}
.topbar-title{font-size:1.38rem;font-weight:700;line-height:1.15}
.topbar-org{font-size:.82rem;color:#c3d5e8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.topbar-controls{display:flex;align-items:center;gap:.45rem;flex-shrink:0}
.clock-well{display:flex;align-items:baseline;gap:.4rem;padding:0 .35rem;font-size:.86rem}
.clock-date{color:#c3d5e8}.clock-time{font-size:1.12rem;font-weight:600}

.btn-control,.sync-status-btn,.link-btn,.sec-total-pill,.diag-chip-btn,.tab-btn{
  display:inline-flex;align-items:center;gap:.35rem;border:1px solid var(--line);border-radius:var(--r);
  background:var(--card);padding:.35rem .65rem;font-size:.84rem;font-weight:500;white-space:nowrap
}
.topbar .btn-control,.topbar .sync-status-btn{background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.26);color:#fff}
.topbar .btn-primary-action{background:#fff;border-color:#fff;color:#0a1929;font-weight:600}
.link-btn,.sec-total-pill,.diag-chip-btn{padding:.18rem .55rem;font-size:.8rem;font-weight:600;color:var(--primary);background:transparent}
button:hover{border-color:var(--primary)}
.sync-status-btn::before,.toggle-dot{content:"";width:.48rem;height:.48rem;border-radius:50%;background:var(--ok)}
.topbar .sync-status-btn::before,.topbar .toggle-dot{background:#5be0a5}
.sync-status-btn.warn::before{background:#ffc966}.sync-status-btn.err::before{background:#ff888f}
[aria-pressed=false] .toggle-dot{background:#90a4b8}
.spinning{animation:spin .5s}@keyframes spin{to{transform:rotate(360deg)}}

.attention{display:flex;align-items:stretch;gap:.45rem;flex-shrink:0}
.attention b.t{align-self:center;font-size:.86rem;color:var(--mut);white-space:nowrap;margin-right:.15rem}
.att{flex:1;display:flex;align-items:center;gap:.5rem;background:var(--card);border:1px solid var(--line);border-left:.28rem solid var(--c);border-radius:var(--r);padding:.28rem .65rem}
.att strong{font-size:1.45rem;font-weight:700;color:var(--c);line-height:1}
.att span{font-size:.84rem;font-weight:500;line-height:1.15}

.page-grid{flex:1;min-height:0;display:flex;flex-direction:column;gap:.5rem}
.ops-ext-row{order:1;flex:.86;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:.5rem;min-height:0}
.mprs-panel{order:2;flex:.92;min-height:0}
.security-stack{order:3;flex:1.72;display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:minmax(0,1fr);gap:.5rem;min-height:0}
.ampu-panel{order:4;flex:none}
[data-swap="1"] .security-stack{order:0}

.panel,.sec-panel,.ops-ext-panel{
  display:flex;flex-direction:column;gap:.32rem;background:var(--card);border:1px solid var(--line);
  border-radius:calc(var(--r)*1.3);padding:.48rem .72rem;min-height:0;box-shadow:0 1px 2px rgba(15,33,54,.06)
}
.panel-header,.sec-header{display:flex;align-items:center;justify-content:space-between;gap:.5rem}
.head-text{display:flex;flex-direction:column;gap:.05rem;min-width:0}
.panel-title,.sec-title{font-size:1.05rem;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.desc{font-size:.78rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.panel-actions,.sec-actions{display:flex;align-items:center;gap:.35rem;flex-shrink:0}
.fresh-pill{font-size:.74rem;padding:.08rem .42rem;border-radius:var(--r);background:var(--soft);border:1px solid var(--line);color:var(--mut);white-space:nowrap}
.fresh-pill.stale{color:var(--warning);border-color:color-mix(in srgb,var(--warning) 45%,var(--line))}

.sar-grid{flex:1;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:.42rem;min-height:0}
.cards-2,.cards-3{flex:1;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:.42rem;min-height:0}
.ext-grid-2{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:.42rem;min-height:0}
.ext-grid-3{flex:1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.38rem;min-height:0}
.ext-grid-4{flex:1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.38rem;min-height:0}

.kpi-tile,.sec-stat-btn,.ext-tile{
  display:flex;flex-direction:column;justify-content:space-between;gap:.15rem;
  background:var(--soft);border:1px solid var(--line);border-radius:var(--r);
  padding:.38rem .58rem;min-height:0;overflow:hidden;position:relative
}
.kpi-label,.sec-stat-label,.ext-lbl{font-size:.86rem;font-weight:600;color:var(--ink);line-height:1.18}
.ext-lbl{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:.82rem}
.sec-stat-top{display:flex;justify-content:space-between;align-items:center;width:100%}
.kpi-figures{flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:.2rem}
.kpi-primary-block{display:flex;align-items:baseline;justify-content:space-between;gap:.35rem}
.kpi-value-row{display:flex;align-items:center;gap:.35rem}
.kpi-hero,.sec-stat-num{font-size:2.55rem;font-weight:700;line-height:1;letter-spacing:-.02em;white-space:nowrap}
.ext-val{font-size:1.75rem;font-weight:700;line-height:1.05;white-space:nowrap}
#sar-units-ratio{font-size:2.1rem}
.kpi-period,.kpi-ytd-label,.sec-stat-hint,.ext-sub{font-size:.76rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi-ytd-block{display:flex;justify-content:space-between;align-items:baseline;border-top:1px solid var(--line);padding-top:.2rem}
.kpi-ytd-val{font-size:1.15rem;font-weight:700}

.num-sage,.accent-sage{color:var(--ok)}
.num-amber,.accent-amber{color:var(--warning)}
.num-error{color:var(--error)}
.num-cyan,.accent-cyan{color:var(--primary)}
.num-muted{color:var(--mut)}

.ring{
  position:absolute;right:.65rem;top:52%;translate:0 -50%;width:3.8rem;height:3.8rem;border-radius:50%;
  display:grid;place-items:center;font-size:.86rem;font-weight:600;
  background:radial-gradient(closest-side,var(--soft) 73%,transparent 75%),conic-gradient(var(--c) calc(var(--p)*1%),var(--line) 0)
}
.readiness-bar-track,.ratio-bar{display:flex;gap:2px;height:.32rem;flex-shrink:0;border-radius:1rem;overflow:hidden;background:var(--line);width:100%}
.readiness-bar-fill,.ratio-seg-sage{background:var(--ok)}.ratio-seg-cyan{background:var(--primary)}.ratio-seg-amber{background:var(--warning)}.ratio-seg-muted{background:#8b9aa9}

.trend-pill svg{width:.95rem;height:.95rem;display:block}.trend-up{color:var(--primary)}.trend-down{color:var(--warning)}.trend-flat{color:var(--mut)}
html:not([data-flat="1"]) .trend-flat,html[data-trends="0"] .trend-indicator,html:not([data-sql="1"]) .diag-chip-btn,html[data-strip="0"] .attention{display:none}

.ampu-grid{display:none;grid-template-columns:1fr 1.05fr;gap:.85rem;min-height:0;flex:1}
.ampu-open{position:fixed;inset:7dvh 6vw;z-index:6;box-shadow:0 0 0 100vmax rgba(6,18,30,.6)}
.ampu-open .ampu-grid{display:grid}
#ampu-toggle{background:var(--primary);border-color:var(--primary);color:#fff;padding:.3rem .8rem}
.sub-well{display:flex;flex-direction:column;min-height:0}
.sub-well-header{display:flex;justify-content:space-between;font-size:.84rem;font-weight:600;color:var(--mut);padding-bottom:.25rem;border-bottom:2px solid var(--line)}
.status-list{flex:1;display:flex;flex-direction:column;min-height:0;overflow:auto}
.list-row-btn{display:flex;align-items:center;justify-content:space-between;gap:.5rem;width:100%;background:none;border:0;border-bottom:1px solid var(--line);padding:.35rem .3rem}
.list-row-btn:last-child{border-bottom:0}.list-row-btn:hover{background:var(--soft)}
.row-main{display:flex;flex-direction:column;flex:1}.row-name{font-size:.94rem;font-weight:600}.row-meta{font-size:.8rem;color:var(--mut)}

.badge{--c:var(--mut);display:inline-flex;padding:.12rem .5rem;border-radius:var(--r);font-size:.78rem;font-weight:600;white-space:nowrap;color:var(--c);background:color-mix(in srgb,var(--c) 12%,transparent)}
.badge-sage{--c:var(--ok)}.badge-amber{--c:var(--warning)}.badge-error{--c:var(--error)}.badge-cyan{--c:var(--primary)}

.modal-backdrop{position:fixed;inset:0;display:none;place-items:center;padding:1rem;background:rgba(6,18,30,.58);z-index:10}
.modal-backdrop.open{display:grid}
.modal-dialog,#settings-dialog{display:flex;flex-direction:column;width:min(76rem,95vw);max-height:89dvh;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:calc(var(--r)*1.4);box-shadow:0 1.5rem 4rem rgba(0,0,0,.32);overflow:hidden}
[data-modal=compact] .modal-dialog{width:min(56rem,94vw)}[data-modal=wide] .modal-dialog{width:96vw;height:92dvh;max-height:92dvh}
.modal-header,.modal-toolbar,.modal-footer,.modal-body{padding:.75rem 1.15rem}
.modal-header,.modal-footer{display:flex;justify-content:space-between;align-items:center;gap:1rem;border-bottom:1px solid var(--line)}
.modal-footer{border:0;border-top:1px solid var(--line);font-size:.8rem;color:var(--mut)}
.modal-title{font-size:1.22rem;font-weight:700}.modal-subtitle{font-size:.84rem;color:var(--mut)}
.modal-close{background:none;border:1px solid var(--line);border-radius:var(--r);padding:.45rem;display:flex}
.modal-toolbar{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:.6rem;border-bottom:1px solid var(--line)}
.modal-tabs{display:flex;gap:.3rem;flex-wrap:wrap}.tab-btn.active{background:var(--tint);border-color:var(--primary);font-weight:600}
.modal-controls-right{display:flex;gap:.55rem;align-items:flex-end;flex-wrap:wrap}
.field-group{display:flex;flex-direction:column;gap:.2rem;min-width:11rem}.field-label{font-size:.76rem;color:var(--mut)}
.field-input,select{background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.36rem .55rem;font-size:.86rem}
.modal-body{overflow:auto;flex:1}

.data-table{width:100%;border-collapse:collapse;font-size:.9rem}
.data-table th,.data-table td{text-align:left;padding:.45rem .55rem;border-bottom:1px solid var(--line)}
.data-table th{position:sticky;top:0;background:var(--card);font-size:.8rem;color:var(--mut);z-index:1}
.data-table .num-cell{text-align:right}
.vscroll-wrap{max-height:54dvh;overflow:auto;border:1px solid var(--line);border-radius:var(--r)}
.vscroll-wrap .data-table th{top:0;box-shadow:0 1px 0 var(--line)}

.detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(12.5rem,1fr));gap:.7rem;margin-bottom:.75rem}
.detail-card{background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.7rem;display:flex;flex-direction:column;gap:.25rem}
.notice-banner{background:color-mix(in srgb,var(--warning) 8%,var(--card));border:1px solid color-mix(in srgb,var(--warning) 38%,var(--line));border-left:.28rem solid var(--warning);border-radius:var(--r);padding:.55rem .8rem;margin-bottom:.7rem;font-size:.86rem}
.empty-state{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.45rem;padding:2rem;text-align:center;color:var(--mut)}
.empty-state strong{color:var(--ink);font-size:1rem}

.vdm-bars{display:grid;grid-template-columns:repeat(auto-fit,minmax(17rem,1fr));gap:.75rem;margin-bottom:.75rem}
.vdm-bar-card{background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.65rem .8rem}
.vdm-bar-card h4{margin:0 0 .45rem;font-size:.88rem}
.vdm-bar-row{display:grid;grid-template-columns:minmax(0,1.2fr) 2fr auto;align-items:center;gap:.5rem;margin:.28rem 0;font-size:.82rem}
.vdm-bar-track{height:.5rem;background:var(--line);border-radius:1rem;overflow:hidden}
.vdm-bar-fill{height:100%;background:var(--primary);border-radius:1rem}
.vdm-filters{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin-bottom:.65rem;padding:.55rem .7rem;background:var(--soft);border:1px solid var(--line);border-radius:var(--r)}
.vdm-chk{display:inline-flex;align-items:center;gap:.35rem;font-size:.84rem;cursor:pointer}

#settings-dialog{padding:0;width:min(46rem,94vw)}#settings-dialog:not([open]){display:none}#settings-dialog::backdrop{background:rgba(6,18,30,.35)}
.set{display:grid;grid-template-columns:13rem 1fr;gap:.65rem;align-items:center}
.set input[type=range]{width:100%;accent-color:var(--primary)}
.sw{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap}
.sw button{width:1.7rem;height:1.7rem;border-radius:50%;border:2px solid var(--card);box-shadow:0 0 0 1px var(--line)}
.sw button[aria-pressed=true]{box-shadow:0 0 0 2px var(--ink)}
.set-blocks{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.4rem;padding:.5rem;background:var(--soft);border:1px solid var(--line);border-radius:var(--r)}
.blk-chk{display:flex;align-items:center;gap:.45rem;font-size:.84rem;cursor:pointer}

html[data-blk-cargo="0"] [aria-labelledby=ext-cargo-heading],
html[data-blk-calls="0"] [aria-labelledby=ext-calls-heading],
html[data-blk-damage="0"] [aria-labelledby=ext-damage-heading],
html[data-blk-mprs="0"] [aria-labelledby=mprs-heading],
html[data-blk-ports="0"] [aria-labelledby=sec-ports-heading],
html[data-blk-fac="0"] [aria-labelledby=sec-facilities-heading],
html[data-blk-docs="0"] [aria-labelledby=sec-docs-heading],
html[data-blk-vessels="0"] [aria-labelledby=sec-vessels-heading],
html[data-blk-ampu="0"] [aria-labelledby=ampu-heading],
html[data-blk-cargo="0"][data-blk-calls="0"][data-blk-damage="0"] .ops-ext-row,
html[data-blk-ports="0"][data-blk-fac="0"][data-blk-docs="0"][data-blk-vessels="0"] .security-stack{display:none}

@media(max-width:1280px){.ring{width:3.2rem;height:3.2rem;font-size:.8rem}.kpi-hero,.sec-stat-num{font-size:2.1rem}#sar-units-ratio{font-size:1.75rem}.ext-val{font-size:1.45rem}}
@media(max-width:1024px){
  html{font-size:calc(14px*var(--us))}.dashboard-shell{height:auto;overflow:visible}
  .topbar,.topbar-controls,.attention{flex-wrap:wrap}
  .ops-ext-row,.security-stack,.sar-grid{grid-template-columns:1fr 1fr;grid-auto-flow:row}
}
@media(max-width:640px){
  .ops-ext-row,.security-stack,.sar-grid,.ampu-grid,.set,.cards-2,.cards-3,.ext-grid-2,.ext-grid-3,.ext-grid-4{grid-template-columns:1fr;grid-auto-flow:row}
}
  </style>
</head>
<body>
  <div class="dashboard-shell">
    <header class="topbar">
      <div class="topbar-left">
        <div class="ministry-emblem" aria-hidden="true">
          <svg class="i" viewBox="0 0 24 24"><path d="M3 21h18M5 18v-7M10 18v-7M14 18v-7M19 18v-7M12 3l9 5H3z"/></svg>
        </div>
        <div>
          <h1 class="topbar-title">Оперативний дашборд</h1>
          <p class="topbar-org"><span id="ministry-name">Міністерство з відновлення, інфраструктури та транспорту України</span> · <span id="department-name">Департамент морського та внутрішнього водного транспорту</span></p>
        </div>
      </div>

      <div class="topbar-controls">
        <button type="button" class="sync-status-btn" id="ops-sync-label" onclick="openSyncDiagnosticsModal()">Підключення…</button>
        <div class="clock-well" title="Поточний час та дата звернення (Київ)">
          <span class="clock-date" id="header-date">--.--.----</span>
          <span class="clock-time" id="header-time">--:--:--</span>
        </div>
        <button type="button" class="btn-control" id="autorefresh-toggle" aria-pressed="true" onclick="toggleAutoRefresh()">
          <span class="toggle-dot" aria-hidden="true"></span>
          <span>Авто: <strong id="autorefresh-state-text">УВІМК</strong></span>
          <span id="autorefresh-countdown">(30 с)</span>
        </button>
        <button type="button" class="btn-control btn-primary-action" id="manual-refresh-btn" onclick="manualRefresh()">
          <svg class="i" id="refresh-icon" viewBox="0 0 24 24"><path d="M20 11a8 8 0 0 0-14-4L4 9M4 4v5h5M4 13a8 8 0 0 0 14 4l2-2M20 20v-5h-5"/></svg>
          <span>Оновити</span>
        </button>
        <button type="button" class="btn-control" onclick="openSettings()" aria-haspopup="dialog">
          <svg class="i" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg>
          <span>Налаштування</span>
        </button>
      </div>
    </header>

    <nav class="attention" id="attention" aria-label="Потребує уваги"></nav>

    <main class="page-grid">
      <section class="ops-ext-row" aria-label="Перевалка, суднозаходи та пошкодження">
        <article class="ops-ext-panel" aria-labelledby="ext-cargo-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="ext-cargo-heading">Перевалка вантажів</h3>
              <p class="desc" id="ext-cargo-period">DataPort · завантаження…</p>
            </div>
            <div class="panel-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-cargo" onclick="openBlockDiagnosticsModal('cargo')">SQL</button>
              <button type="button" class="link-btn" onclick="openCargoStatsModal('all')">Порти →</button>
            </div>
          </div>
          <div class="ext-grid-2">
            <button type="button" class="ext-tile" onclick="openCargoStatsModal('great_odessa')">
              <span class="ext-lbl">Велика Одеса</span>
              <span class="ext-val" id="ext-cargo-odessa">0</span>
              <span class="ext-sub" id="ext-cargo-odessa-sub">тис. т</span>
            </button>
            <button type="button" class="ext-tile" onclick="openCargoStatsModal('danube')">
              <span class="ext-lbl">Дунайський кластер</span>
              <span class="ext-val" id="ext-cargo-danube">0</span>
              <span class="ext-sub" id="ext-cargo-danube-sub">тис. т</span>
            </button>
          </div>
          <div class="ratio-bar" id="ext-cargo-bar" aria-hidden="true">
            <div class="ratio-seg-cyan" style="width:0%"></div>
            <div class="ratio-seg-sage" style="width:0%"></div>
          </div>
        </article>

        <article class="ops-ext-panel" aria-labelledby="ext-calls-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="ext-calls-heading">Суднозаходи та канали</h3>
              <p class="desc" id="ext-calls-sub">Порти · Коридор · Суліна / Бистре</p>
            </div>
            <div class="panel-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-calls" onclick="openBlockDiagnosticsModal('calls')">SQL</button>
              <button type="button" class="link-btn" onclick="openVesselCallsModal('ports')">Детальніше →</button>
            </div>
          </div>
          <div class="ext-grid-3">
            <button type="button" class="ext-tile" onclick="openVesselCallsModal('ports')">
              <span class="ext-lbl">Порти (всього)</span>
              <span class="ext-val" id="ext-calls-ports">0</span>
              <span class="ext-sub" id="ext-calls-ports-sub">—</span>
            </button>
            <button type="button" class="ext-tile" onclick="openVesselCallsModal('corridor')">
              <span class="ext-lbl">Коридор (В. Одеса)</span>
              <span class="ext-val" id="ext-calls-corridor">0</span>
              <span class="ext-sub" id="ext-calls-corridor-sub">—</span>
            </button>
            <button type="button" class="ext-tile" onclick="openVesselCallsModal('canals')">
              <span class="ext-lbl">Черга Суліни</span>
              <span class="ext-val" id="ext-sulina-queue">0</span>
              <span class="ext-sub" id="ext-canals-sub">Бистре: 0</span>
            </button>
          </div>
        </article>

        <article class="ops-ext-panel" aria-labelledby="ext-damage-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="ext-damage-heading">Уражена інфраструктура та судна</h3>
              <p class="desc" id="ext-damage-sub">DataPort · VesselDamageMonitor · АМПУ</p>
            </div>
            <div class="panel-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-damage" onclick="openBlockDiagnosticsModal('damage')">SQL</button>
              <button type="button" class="link-btn" onclick="openDamageRegistryModal('vdm')">Реєстр втрат →</button>
            </div>
          </div>
          <div class="ext-grid-4">
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('attacks')">
              <span class="ext-lbl">Об’єкти</span>
              <span class="ext-val num-error" id="ext-dmg-objects">0</span>
              <span class="ext-sub" id="ext-dmg-objects-sub">Δ 0</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('vdm')">
              <span class="ext-lbl">Судна (VDM)</span>
              <span class="ext-val num-amber" id="ext-dmg-vessels">0</span>
              <span class="ext-sub" id="ext-dmg-vessels-sub">унік. 0</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('vdm')">
              <span class="ext-lbl">Постраждалі</span>
              <span class="ext-val" id="ext-dmg-casualties">0</span>
              <span class="ext-sub" id="ext-dmg-casualties-sub">осіб</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('incidents')">
              <span class="ext-lbl">АМПУ (доба)</span>
              <span class="ext-val num-amber" id="ext-dmg-incidents">0</span>
              <span class="ext-sub" id="ext-dmg-incidents-sub">ПЗ неакт.: 0</span>
            </button>
          </div>
        </article>
      </section>

      <article class="panel mprs-panel" aria-labelledby="mprs-heading">
        <div class="panel-header">
          <div class="head-text">
            <h3 class="panel-title" id="mprs-heading">КП «МПРС» — Морська пошуково-рятувальна служба</h3>
            <p class="desc" id="mprs-subtitle">Поточне зведення за добу та з початку року</p>
          </div>
          <div class="panel-actions">
            <span class="fresh-pill" id="mprs-fresh-pill">Дані: —</span>
            <button type="button" class="diag-chip-btn" id="diag-btn-mprs" onclick="openBlockDiagnosticsModal('mprs')">SQL</button>
            <button type="button" class="link-btn" onclick="openSarDetailsModal()">Сили та засоби →</button>
          </div>
        </div>

        <div class="sar-grid">
          <button type="button" class="kpi-tile" onclick="openSarKpiModal('distress')">
            <div class="kpi-label">Сигнали лиха</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero accent-cyan" id="sar-distress-24h">0</span><span class="trend-indicator" id="trend-sar-distress-24h"></span></span>
                <span class="kpi-period">за добу</span>
              </div>
              <div class="kpi-ytd-block"><span class="kpi-ytd-label">з поч. року</span><span class="kpi-ytd-val" id="sar-distress-ytd">0</span></div>
            </div>
          </button>

          <button type="button" class="kpi-tile" onclick="openSarKpiModal('operations')">
            <div class="kpi-label">Рятувальні операції</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero accent-cyan" id="sar-ops-24h">0</span><span class="trend-indicator" id="trend-sar-ops-24h"></span></span>
                <span class="kpi-period">за добу</span>
              </div>
              <div class="kpi-ytd-block"><span class="kpi-ytd-label">з поч. року</span><span class="kpi-ytd-val" id="sar-ops-ytd">0</span></div>
            </div>
          </button>

          <button type="button" class="kpi-tile" onclick="openSarKpiModal('rescued')">
            <div class="kpi-label">Врятовано осіб</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero accent-sage" id="sar-rescued-24h">0</span><span class="trend-indicator" id="trend-sar-rescued-24h"></span></span>
                <span class="kpi-period">за добу</span>
              </div>
              <div class="kpi-ytd-block"><span class="kpi-ytd-label">з поч. року</span><span class="kpi-ytd-val" id="sar-rescued-ytd">0</span></div>
            </div>
          </button>

          <button type="button" class="kpi-tile" onclick="openSarKpiModal('escort')">
            <div class="kpi-label">Супровід суден</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero" id="sar-escort-24h">0</span><span class="trend-indicator" id="trend-sar-escort-24h"></span></span>
                <span class="kpi-period">за добу</span>
              </div>
              <div class="kpi-ytd-block"><span class="kpi-ytd-label">з поч. року</span><span class="kpi-ytd-val" id="sar-escort-ytd">0</span></div>
            </div>
          </button>

          <button type="button" class="kpi-tile" onclick="openSarKpiModal('safety')">
            <div class="kpi-label">Повідомлення Safety</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero accent-amber" id="sar-safety-24h">0</span><span class="trend-indicator" id="trend-sar-safety-24h"></span></span>
                <span class="kpi-period">за добу</span>
              </div>
              <div class="kpi-ytd-block"><span class="kpi-ytd-label">з поч. року</span><span class="kpi-ytd-val" id="sar-safety-ytd">0</span></div>
            </div>
          </button>

          <button type="button" class="kpi-tile" onclick="openSarDetailsModal()">
            <div class="kpi-label">Готовність одиниць</div>
            <div class="kpi-figures">
              <div class="kpi-primary-block">
                <span class="kpi-value-row"><span class="kpi-hero accent-sage" id="sar-units-ratio">0 / 0</span><span class="trend-indicator" id="trend-sar-units"></span></span>
                <span class="kpi-period" id="sar-units-pct">0%</span>
              </div>
              <div class="readiness-bar-track" aria-hidden="true"><div class="readiness-bar-fill" id="sar-units-bar" style="width:0%"></div></div>
            </div>
          </button>
        </div>
      </article>

      <section class="security-stack" aria-label="Морська безпека та реєстри">
        <article class="sec-panel" aria-labelledby="sec-ports-heading">
          <div class="sec-header">
            <div class="head-text"><h3 class="sec-title" id="sec-ports-heading">Зведення по портах</h3></div>
            <div class="sec-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-ports" onclick="openBlockDiagnosticsModal('ports')">SQL</button>
              <button type="button" class="sec-total-pill" onclick="openPortsModal('all')">Усього: <span id="sec-ports-total">0</span></button>
            </div>
          </div>
          <div class="cards-3">
            <button type="button" class="sec-stat-btn" onclick="openPortsModal('open')">
              <div class="sec-stat-top"><span class="sec-stat-label">Відкриті</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-sage" id="sec-ports-open">0</span><span class="trend-indicator" id="trend-sec-ports-open"></span></span>
              <span class="sec-stat-hint">Діючий режим</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openPortsModal('closed')">
              <div class="sec-stat-top"><span class="sec-stat-label">Закриті</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-amber" id="sec-ports-closed">0</span><span class="trend-indicator" id="trend-sec-ports-closed"></span></span>
              <span class="sec-stat-hint">Тимчасово закриті</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openPortsModal('inactive')">
              <div class="sec-stat-top"><span class="sec-stat-label">Неактивні</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-muted" id="sec-ports-inactive">0</span><span class="trend-indicator" id="trend-sec-ports-inactive"></span></span>
              <span class="sec-stat-hint">Окуповані / Крим</span>
            </button>
          </div>
          <div class="ratio-bar" id="sec-ports-bar" aria-hidden="true"><div class="ratio-seg-sage"></div><div class="ratio-seg-amber"></div><div class="ratio-seg-muted"></div></div>
        </article>

        <article class="sec-panel" aria-labelledby="sec-facilities-heading">
          <div class="sec-header">
            <div class="head-text"><h3 class="sec-title" id="sec-facilities-heading">Портові засоби (ISPS)</h3></div>
            <div class="sec-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-facilities" onclick="openBlockDiagnosticsModal('facilities')">SQL</button>
              <button type="button" class="sec-total-pill" onclick="openFacilitiesModal('all')">Усього: <span id="sec-fac-total">0</span></button>
            </div>
          </div>
          <div class="cards-2">
            <button type="button" class="sec-stat-btn" onclick="openFacilitiesModal('open')">
              <div class="sec-stat-top"><span class="sec-stat-label">Відкриті</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-sage" id="sec-fac-open">0</span><span class="trend-indicator" id="trend-sec-fac-open"></span></span>
              <span class="sec-stat-hint" id="sec-fac-open-hint">0%</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openFacilitiesModal('inactive')">
              <div class="sec-stat-top"><span class="sec-stat-label">Неактивні</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-muted" id="sec-fac-inactive">0</span><span class="trend-indicator" id="trend-sec-fac-inactive"></span></span>
              <span class="sec-stat-hint" id="sec-fac-inactive-hint">0%</span>
            </button>
          </div>
          <div class="ratio-bar" id="sec-fac-bar" aria-hidden="true"><div class="ratio-seg-sage"></div><div class="ratio-seg-muted"></div></div>
        </article>

        <article class="sec-panel" aria-labelledby="sec-docs-heading">
          <div class="sec-header">
            <div class="head-text"><h3 class="sec-title" id="sec-docs-heading">Акти відповідності та плани охорони</h3></div>
            <div class="sec-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-docs" onclick="openBlockDiagnosticsModal('docs')">SQL</button>
              <button type="button" class="link-btn" onclick="openSecurityDocsModal('all')">Реєстр планів →</button>
            </div>
          </div>
          <div class="cards-3">
            <button type="button" class="sec-stat-btn" onclick="openSecurityDocsModal('acts')">
              <div class="sec-stat-top"><span class="sec-stat-label">Акти SoCPF</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-cyan" id="sec-acts-count">0</span><span class="trend-indicator" id="trend-sec-acts-count"></span></span>
              <span class="sec-stat-hint">Чинні</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openSecurityDocsModal('active_plans')">
              <div class="sec-stat-top"><span class="sec-stat-label">Діючі PFSP</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-sage" id="sec-plans-active">0</span><span class="trend-indicator" id="trend-sec-plans-active"></span></span>
              <span class="sec-stat-hint">Схвалені</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openSecurityDocsModal('inactive_plans')">
              <div class="sec-stat-top"><span class="sec-stat-label">Призупинені</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-error" id="sec-plans-inactive">0</span><span class="trend-indicator" id="trend-sec-plans-inactive"></span></span>
              <span class="sec-stat-hint">Недіючі</span>
            </button>
          </div>
        </article>

        <article class="sec-panel" aria-labelledby="sec-vessels-heading">
          <div class="sec-header">
            <div class="head-text"><h3 class="sec-title" id="sec-vessels-heading">Конвенційні судна та ISSC</h3></div>
            <div class="sec-actions">
              <button type="button" class="diag-chip-btn" id="diag-btn-vessels" onclick="openBlockDiagnosticsModal('vessels')">SQL</button>
              <button type="button" class="link-btn" onclick="openVesselsModal()">Структура →</button>
            </div>
          </div>
          <div class="cards-2">
            <button type="button" class="sec-stat-btn" onclick="openVesselsModal()">
              <div class="sec-stat-top"><span class="sec-stat-label">Під прапором України</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-cyan" id="sec-vessels-count">0</span><span class="trend-indicator" id="trend-sec-vessels-count"></span></span>
              <span class="sec-stat-hint">SOLAS / ISPS</span>
            </button>
            <button type="button" class="sec-stat-btn" onclick="openVesselsModal()">
              <div class="sec-stat-top"><span class="sec-stat-label">Видані ISSC</span></div>
              <span class="kpi-value-row"><span class="sec-stat-num num-sage" id="sec-issc-count">0</span><span class="trend-indicator" id="trend-sec-issc-count"></span></span>
              <span class="sec-stat-hint" id="sec-issc-hint">0%</span>
            </button>
          </div>
          <div class="ratio-bar" id="sec-vessels-bar" aria-hidden="true"><div class="ratio-seg-cyan"></div><div class="ratio-seg-amber"></div></div>
        </article>
      </section>

      <article class="panel ampu-panel" aria-labelledby="ampu-heading">
        <div class="panel-header">
          <div class="head-text">
            <h3 class="panel-title" id="ampu-heading">ДП «АМПУ» — Оперативний стан портів і каналів</h3>
            <p class="desc" id="ampu-summary"></p>
          </div>
          <div class="panel-actions">
            <button type="button" class="diag-chip-btn" id="diag-btn-ampu" onclick="openBlockDiagnosticsModal('ampu')">SQL</button>
            <button type="button" class="link-btn" id="ampu-toggle" aria-expanded="false" onclick="toggleAmpu()">Показати порти й канали</button>
          </div>
        </div>
        <div class="ampu-grid">
          <div class="sub-well">
            <div class="sub-well-header"><span id="operating-ports-heading">Діючі порти</span><span>Статус</span></div>
            <div class="status-list" id="operating-ports-list"></div>
          </div>
          <div class="sub-well">
            <div class="sub-well-header"><span id="channels-heading">Канали та коридор</span><span>Режим</span></div>
            <div class="status-list" id="channels-list"></div>
          </div>
        </div>
      </article>
    </main>
  </div>

  <div class="modal-backdrop" id="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="modal-title" onclick="handleBackdropClick(event)">
    <div class="modal-dialog">
      <div class="modal-header">
        <div>
          <h2 class="modal-title" id="modal-title">Детальна інформація</h2>
          <p class="modal-subtitle" id="modal-subtitle">Реєстр</p>
        </div>
        <button type="button" class="modal-close" aria-label="Закрити" onclick="closeModal()">
          <svg class="i" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg>
        </button>
      </div>

      <div class="modal-toolbar" id="modal-toolbar" style="display:none;">
        <div class="modal-tabs" id="modal-tabs"></div>
        <div class="modal-controls-right">
          <div class="field-group" id="modal-period-group" style="display:none;">
            <label class="field-label" for="modal-period-select">Дата / Період зрізу</label>
            <select class="field-input" id="modal-period-select" onchange="onModalPeriodChange(this.value)"></select>
          </div>
          <div class="field-group" id="modal-search-group">
            <label class="field-label" for="modal-search-input">Пошук</label>
            <input type="text" class="field-input" id="modal-search-input" placeholder="Назва, порт, IMO…" oninput="onModalSearch(this.value)">
          </div>
        </div>
      </div>

      <div class="modal-body" id="modal-body"></div>

      <div class="modal-footer">
        <span id="modal-footer-left">Записів: 0</span>
        <span id="modal-footer-right">Дата звернення: --.--.----</span>
      </div>
    </div>
  </div>

  <dialog id="settings-dialog" aria-labelledby="set-title">
    <div class="modal-header">
      <h2 class="modal-title" id="set-title">Налаштування дашборду та джерел</h2>
      <button type="button" class="btn-control" onclick="this.closest('dialog').close()">Готово</button>
    </div>
    <div class="modal-body" style="display:grid;gap:.6rem">
      <label class="set"><span>Режим теми</span><select data-k="mode"><option value="light">Світлий</option><option value="dark">Темний</option><option value="auto">Системний</option></select></label>
      <div class="set"><span>Акцент</span><div class="sw"><button type="button" data-accent="#245482" style="background:#245482"></button><button type="button" data-accent="#1d4f9e" style="background:#1d4f9e"></button><button type="button" data-accent="#0f6b66" style="background:#0f6b66"></button><button type="button" data-accent="#3f4f63" style="background:#3f4f63"></button><input type="color" data-k="accent"></div></div>
      <label class="set"><span>Фон</span><select data-k="tone"><option value="cool">Холодний</option><option value="neutral">Нейтральний</option><option value="warm">Теплий</option></select></label>
      <label class="set"><span>Масштаб</span><input type="range" data-k="scale" min="0.9" max="1.2" step="0.05"></label>
      <label class="set"><span>Порядок</span><select data-k="swap"><option value="0">Аналітика → МПРС → Безпека</option><option value="1">Безпека зверху</option></select></label>
      <label class="set"><span>Модальні вікна</span><select data-k="modal"><option value="standard">Стандартні</option><option value="compact">Компактні</option><option value="wide">На весь екран</option></select></label>
      <label class="set"><span>Потребує уваги</span><select data-k="strip"><option value="1">Показувати</option><option value="0">Приховати</option></select></label>
      <label class="set"><span>Індикатори змін</span><select data-k="trends"><option value="1">Показувати</option><option value="0">Приховати</option></select></label>
      <label class="set"><span>SQL-кнопки</span><select data-k="sql"><option value="0">Приховати</option><option value="1">Показувати</option></select></label>
      <label class="set"><span>Автооновлення</span><select data-k="period"><option value="30">30 сек</option><option value="60">1 хв</option><option value="300">5 хв</option></select></label>

      <div style="border-top:1px solid var(--line);padding-top:.55rem;display:grid;gap:.45rem">
        <strong style="font-size:.86rem">Підключення VesselDamageMonitor (Supabase або JSON)</strong>
        <label class="set"><span>VDM Supabase URL</span><input type="url" class="field-input" data-k="vdmUrl" placeholder="https://xxxx.supabase.co"></label>
        <label class="set"><span>VDM Anon Key</span><input type="text" class="field-input" data-k="vdmKey" placeholder="sb_publishable_... або eyJ..."></label>
        <label class="set"><span>VDM Таблиця / View</span><input type="text" class="field-input" data-k="vdmTable" placeholder="v_incidents (або порожньо)"></label>
        <label class="set"><span>Або VDM JSON URL</span><input type="url" class="field-input" data-k="vdmJsonUrl" placeholder="https://raw.githubusercontent.com/.../data.json"></label>
      </div>

      <div style="border-top:1px solid var(--line);padding-top:.55rem">
        <div style="font-size:.84rem;font-weight:600;margin-bottom:.35rem">Блоки на екрані</div>
        <div class="set-blocks">
          <label class="blk-chk"><input type="checkbox" data-k="blkCargo"><span>Перевалка</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkCalls"><span>Суднозаходи та канали</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkDamage"><span>Ураження / VDM</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkMprs"><span>КП «МПРС»</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkPorts"><span>Порти</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkFac"><span>Портові засоби</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkDocs"><span>Акти / Плани</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkVessels"><span>Судна / ISSC</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkAmpu"><span>ДП «АМПУ»</span></label>
        </div>
      </div>
    </div>
    <div class="modal-footer">
      <span>Кеш: IndexedDB · Транспорт: MessagePack / RFC 6902 Patch</span>
      <button type="button" class="btn-control" id="set-reset">Скинути</button>
    </div>
  </dialog>

  <script id="fallback-dashboard-data" type="application/json">__FALLBACK_JSON__</script>

  <script>
  (function () {
    'use strict';

    var SUPABASE_CONFIG = {
      url: 'https://bwbbchtyrjuapmgffwnb.supabase.co',
      anonKey: 'sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ'
    };

    var UI_KEY = 'miwt_dmvvt_ui_v4';
    var UI_DEF = {
      mode: 'light', accent: '#245482', tone: 'cool', scale: '1', swap: '0',
      modal: 'standard', strip: '1', trends: '1', flat: '0', sql: '0', period: '30',
      vdmUrl: '', vdmKey: '', vdmTable: '', vdmJsonUrl: '',
      blkCargo: '1', blkCalls: '1', blkDamage: '1', blkMprs: '1',
      blkPorts: '1', blkFac: '1', blkDocs: '1', blkVessels: '1', blkAmpu: '1'
    };
    var ui = Object.assign({}, UI_DEF);
    try { Object.assign(ui, JSON.parse(localStorage.getItem(UI_KEY) || '{}')); } catch (e) {}

    var IdbStore = (function () {
      var DB_NAME = 'miwt_ops_cache_v1', STORE = 'kv', dbPromise = null;
      function openDb() {
        if (!('indexedDB' in window)) return Promise.resolve(null);
        if (!dbPromise) {
          dbPromise = new Promise(function (resolve) {
            var req = indexedDB.open(DB_NAME, 1);
            req.onupgradeneeded = function () {
              if (!req.result.objectStoreNames.contains(STORE)) req.result.createObjectStore(STORE);
            };
            req.onsuccess = function () { resolve(req.result); };
            req.onerror = function () { resolve(null); };
          });
        }
        return dbPromise;
      }
      return {
        get: function (key) {
          return openDb().then(function (db) {
            if (!db) return null;
            return new Promise(function (resolve) {
              var req = db.transaction(STORE, 'readonly').objectStore(STORE).get(key);
              req.onsuccess = function () { resolve(req.result || null); };
              req.onerror = function () { resolve(null); };
            });
          });
        },
        set: function (key, val) {
          return openDb().then(function (db) {
            if (!db) return;
            return new Promise(function (resolve) {
              var tx = db.transaction(STORE, 'readwrite');
              tx.objectStore(STORE).put(val, key);
              tx.oncomplete = resolve; tx.onerror = resolve;
            });
          });
        }
      };
    })();

    var WorkerEngine = (function () {
      var src = [
        'const td=new TextDecoder();',
        'function decodeMsgPack(buf){',
        '  const v=new DataView(buf),u=new Uint8Array(buf);let o=0;',
        '  function r(){',
        '    const b=u[o++];',
        '    if(b<=0x7f)return b;if(b>=0xe0)return b-256;',
        '    if((b&0xe0)===0xa0){const l=b&0x1f,s=td.decode(u.subarray(o,o+l));o+=l;return s;}',
        '    if((b&0xf0)===0x90)return arr(b&0x0f);',
        '    if((b&0xf0)===0x80)return obj(b&0x0f);',
        '    switch(b){',
        '      case 0xc0:return null;case 0xc2:return false;case 0xc3:return true;',
        '      case 0xcc:return u[o++];case 0xcd:{const x=v.getUint16(o);o+=2;return x;}',
        '      case 0xce:{const x=v.getUint32(o);o+=4;return x;}case 0xcf:{const x=Number(v.getBigUint64(o));o+=8;return x;}',
        '      case 0xd0:{const x=v.getInt8(o);o+=1;return x;}case 0xd1:{const x=v.getInt16(o);o+=2;return x;}',
        '      case 0xd2:{const x=v.getInt32(o);o+=4;return x;}case 0xd3:{const x=Number(v.getBigInt64(o));o+=8;return x;}',
        '      case 0xca:{const x=v.getFloat32(o);o+=4;return x;}case 0xcb:{const x=v.getFloat64(o);o+=8;return x;}',
        '      case 0xd9:{const l=u[o++],s=td.decode(u.subarray(o,o+l));o+=l;return s;}',
        '      case 0xda:{const l=v.getUint16(o);o+=2;const s=td.decode(u.subarray(o,o+l));o+=l;return s;}',
        '      case 0xdb:{const l=v.getUint32(o);o+=4;const s=td.decode(u.subarray(o,o+l));o+=l;return s;}',
        '      case 0xdc:{const l=v.getUint16(o);o+=2;return arr(l);}case 0xdd:{const l=v.getUint32(o);o+=4;return arr(l);}',
        '      case 0xde:{const l=v.getUint16(o);o+=2;return obj(l);}case 0xdf:{const l=v.getUint32(o);o+=4;return obj(l);}',
        '    }throw new Error("MsgPack tag 0x"+b.toString(16));',
        '  }',
        '  function arr(n){const a=new Array(n);for(let i=0;i<n;i++)a[i]=r();return a;}',
        '  function obj(n){const m={};for(let i=0;i<n;i++){const k=r();m[k]=r();}return m;}',
        '  return r();',
        '}',
        'function unesc(s){return s.replace(/~1/g,"/").replace(/~0/g,"~");}',
        'function applyPatch(doc,ops){',
        '  let root=structuredClone(doc);',
        '  for(const op of ops){',
        '    const parts=op.path.split("/").slice(1).map(unesc);',
        '    if(!parts.length||(parts.length===1&&parts[0]==="")){if(op.op==="replace")root=op.value;continue;}',
        '    let cur=root;for(let i=0;i<parts.length-1;i++)cur=cur[parts[i]];',
        '    const last=parts[parts.length-1];',
        '    if(op.op==="remove"){if(Array.isArray(cur))cur.splice(+last,1);else delete cur[last];}',
        '    else if(op.op==="add"){if(Array.isArray(cur))cur.splice(+last,0,op.value);else cur[last]=op.value;}',
        '    else if(op.op==="replace"){cur[last]=op.value;}',
        '  }return root;',
        '}',
        'self.onmessage=function(ev){',
        '  const {id,type,payload}=ev.data;',
        '  try{',
        '    if(type==="decodeMsgPack")self.postMessage({id,ok:true,result:decodeMsgPack(payload)});',
        '    else if(type==="applyPatch")self.postMessage({id,ok:true,result:applyPatch(payload.base,payload.ops)});',
        '    else if(type==="parseJson")self.postMessage({id,ok:true,result:JSON.parse(payload)});',
        '  }catch(e){self.postMessage({id,ok:false,error:e.message});}',
        '};'
      ].join('\n');
      var w = null, seq = 0, pend = Object.create(null);
      try {
        w = new Worker(URL.createObjectURL(new Blob([src], { type: 'application/javascript' })));
        w.onmessage = function (ev) {
          var p = pend[ev.data.id];
          if (!p) return;
          delete pend[ev.data.id];
          if (ev.data.ok) p.resolve(ev.data.result);
          else p.reject(new Error(ev.data.error));
        };
      } catch (e) { w = null; }
      return {
        run: function (type, payload, transfer) {
          if (!w) {
            if (type === 'parseJson') return Promise.resolve(JSON.parse(payload));
            return Promise.reject(new Error('No WebWorker'));
          }
          var id = ++seq;
          return new Promise(function (resolve, reject) {
            pend[id] = { resolve: resolve, reject: reject };
            w.postMessage({ id: id, type: type, payload: payload }, transfer || []);
          });
        }
      };
    })();

    var AUTO_REFRESH_PERIOD = 30;
    var KYIV_FMT = new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Kyiv', year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
    });
    function kyivParts(d) {
      var o = {};
      KYIV_FMT.formatToParts(d || new Date()).forEach(function (p) { o[p.type] = p.value; });
      return o;
    }
    function formatDateNow(d) { var p = kyivParts(d); return p.day + '.' + p.month + '.' + p.year; }
    function formatTimeNow(d) { var p = kyivParts(d); return p.hour + ':' + p.minute + ':' + p.second; }

    var BLOCK_TABLES = {
      mprs: { title: 'КП «МПРС»', tables: ['sar_metrics', 'sar_units', 'sar_kpi_events'] },
      ampu: { title: 'ДП «АМПУ»', tables: ['operating_ports', 'channels_status'] },
      ports: { title: 'Порти', tables: ['seaports'] },
      facilities: { title: 'Портові засоби', tables: ['port_facilities'] },
      docs: { title: 'Акти та плани', tables: ['port_facilities'] },
      vessels: { title: 'Судна та ISSC', tables: ['vessel_breakdown', 'convention_vessels'] },
      cargo: { title: 'Перевалка', tables: ['ops_hub.get_port_cargo_summary'] },
      calls: { title: 'Суднозаходи / Канали', tables: ['ops_hub.v_canal_queues', 'ops_hub.get_vessel_calls_summary', 'ops_hub.get_corridor_and_attacks_summary'] },
      damage: { title: 'Ураження / VDM', tables: ['ops_hub.get_corridor_and_attacks_summary', 'ops_hub.v_ampu_incidents', 'VesselDamageMonitor'] }
    };

    var TREND_DOM_MAP = {
      'sar.distress24h': 'trend-sar-distress-24h', 'sar.ops24h': 'trend-sar-ops-24h',
      'sar.rescued24h': 'trend-sar-rescued-24h', 'sar.escort24h': 'trend-sar-escort-24h',
      'sar.safety24h': 'trend-sar-safety-24h', 'sar.unitsOnDuty': 'trend-sar-units',
      'sec.portsOpen': 'trend-sec-ports-open', 'sec.portsClosed': 'trend-sec-ports-closed',
      'sec.portsInactive': 'trend-sec-ports-inactive', 'sec.facOpen': 'trend-sec-fac-open',
      'sec.facInactive': 'trend-sec-fac-inactive', 'sec.actsCount': 'trend-sec-acts-count',
      'sec.plansActive': 'trend-sec-plans-active', 'sec.plansInactive': 'trend-sec-plans-inactive',
      'sec.vesselsTotal': 'trend-sec-vessels-count', 'sec.vesselsIssc': 'trend-sec-issc-count'
    };

    var OCCUPIED_PORTS = {
      'бердянськ': 1, 'маріуполь': 1, 'миколаїв': 1, 'ольвія': 1,
      'херсон': 1, 'скадовськ': 1, 'білгород-дністровський': 1, 'білгород-дн.': 1
    };

    var state = {
      autoRefresh: true, countdown: AUTO_REFRESH_PERIOD,
      reportDate: '', lastSyncStamp: '', syncMode: 'init', transportMode: 'fallback',
      syncDiagnostics: [], metricHistory: {}, merkleRoot: '', cachedPayload: null,
      sar: { distress24h: 0, distressYtd: 0, ops24h: 0, opsYtd: 0, rescued24h: 0, rescuedYtd: 0, escort24h: 0, escortYtd: 0, safety24h: 0, safetyYtd: 0, unitsOnDuty: 0, unitsTotal: 1 },
      vesselsSummary: { total: 0, isscIssued: 0 },
      operatingPorts: [], channels: [], allPortsRegistry: [], portFacilities: [],
      sarUnits: [], sarKpiDetails: {}, vesselBreakdown: [], portCargoStats: [],
      vesselCallsByPort: [], corridorStats: [], canalQueues: [], attacksLatest: null,
      attacksRecent: [], ampuIncidents: [], vesselDamageMonitor: null,
      dataportMeta: {}, opsSync: null,
      modalMode: null, modalFilter: 'all', modalPeriod: '__latest__', modalSearch: '',
      vdmFilter: { year: 'all', region: 'all', onlyCas: false, onlyRepeat: false }
    };

    function $(id) { return document.getElementById(id); }
    function setText(id, v) { var e = $(id); if (e) e.textContent = v; }
    function esc(v) { return String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
    function fmtNum(n) { return String(Number(n) || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
    function fmtDelta(n) { var x = Number(n) || 0; return x > 0 ? '+' + x : String(x); }
    function fmtPct(p, t) { return t > 0 ? ((p / t) * 100).toFixed(1) + '%' : '0%'; }
    function fmtKt(v) { var n = Number(v) || 0; return n >= 1000 ? fmtNum(Math.round(n)) : n.toFixed(1); }
    function fmtUaDate(iso) {
      if (!iso) return '';
      var s = String(iso).trim();
      var m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
      if (m) return m[3] + '.' + m[2] + '.' + m[1];
      var ym = s.match(/^(\d{4})-(\d{2})$/);
      return ym ? ym[2] + '.' + ym[1] : s;
    }

    function dedupeBy(list, fn) {
      if (!Array.isArray(list)) return [];
      var seen = Object.create(null), out = [];
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        if (!it || typeof it !== 'object') continue;
        var k = String(fn(it) || '').trim().toLowerCase();
        if (!k || seen[k]) continue;
        seen[k] = true;
        out.push(it);
      }
      return out;
    }

    function classifyCluster(portName, explicit) {
      if (explicit && String(explicit).trim()) return String(explicit).trim();
      var n = String(portName || '').toLowerCase();
      if (/(одес|чорномор|південн)/.test(n)) return 'Велика Одеса';
      if (/(ізмаїл|рені|усть-дунайськ)/.test(n)) return 'Дунайський кластер';
      return 'Інші порти';
    }

    function sanitizeCorridorStats(rows) {
      if (!Array.isArray(rows)) return [];
      var byPer = Object.create(null);
      rows.forEach(function (r) {
        if (!r || typeof r !== 'object') return;
        var p = String(r.period || r.latest_date || '');
        (byPer[p] = byPer[p] || []).push(r);
      });
      var out = [];
      Object.keys(byPer).forEach(function (p) {
        var grp = byPer[p], sigs = Object.create(null), seen = Object.create(null);
        grp.forEach(function (r) {
          if ((Number(r.vessels_count) || 0) > 0) sigs[(Number(r.total_kt) || 0).toFixed(2) + '|' + (Number(r.grain_kt) || 0).toFixed(2)] = true;
        });
        grp.forEach(function (r) {
          var pn = String(r.port_name || '').trim(), pl = pn.toLowerCase(), vc = Number(r.vessels_count) || 0;
          var sig = (Number(r.total_kt) || 0).toFixed(2) + '|' + (Number(r.grain_kt) || 0).toFixed(2);
          if (vc === 0 && OCCUPIED_PORTS[pl] && sigs[sig]) return;
          if (seen[pl]) return;
          seen[pl] = true;
          out.push(r);
        });
      });
      out.sort(function (a, b) {
        var pa = String(a.period || ''), pb = String(b.period || '');
        return pa !== pb ? pb.localeCompare(pa) : ((Number(b.total_kt) || 0) - (Number(a.total_kt) || 0));
      });
      return out;
    }

    function applyDataset(data) {
      if (!data || typeof data !== 'object') return;
      state.cachedPayload = data;
      if (data.reference_date) state.reportDate = String(data.reference_date);
      if (data._merkle && data._merkle.root) state.merkleRoot = data._merkle.root;
      if (data.ministry) setText('ministry-name', data.ministry);
      if (data.department) setText('department-name', data.department);
      if (data.sar) state.sar = Object.assign({}, state.sar, data.sar);
      if (Array.isArray(data.operatingPorts)) state.operatingPorts = dedupeBy(data.operatingPorts, function (p) { return p.id || p.locode || p.name; });
      if (Array.isArray(data.channels)) state.channels = dedupeBy(data.channels, function (c) { return c.id || c.name; });
      if (Array.isArray(data.allPortsRegistry)) state.allPortsRegistry = dedupeBy(data.allPortsRegistry, function (p) { return p.locode || p.name; });
      if (Array.isArray(data.portFacilities)) state.portFacilities = dedupeBy(data.portFacilities, function (f) { return f.id || (f.port + '|' + f.name); });
      if (Array.isArray(data.sarUnits)) state.sarUnits = dedupeBy(data.sarUnits, function (u) { return (u.unit || '') + '|' + (u.base || ''); });
      if (data.sarKpiDetails && typeof data.sarKpiDetails === 'object') state.sarKpiDetails = data.sarKpiDetails;
      if (Array.isArray(data.vesselBreakdown) && data.vesselBreakdown.length) {
        state.vesselBreakdown = dedupeBy(data.vesselBreakdown, function (v) { return (v.category || '') + '|' + (v.flag || ''); });
      }
      if (data.vesselsSummary && Number(data.vesselsSummary.total) > 0) {
        state.vesselsSummary = { total: Number(data.vesselsSummary.total) || 0, isscIssued: Number(data.vesselsSummary.isscIssued) || 0 };
      }
      if (Array.isArray(data.portCargoStats)) state.portCargoStats = data.portCargoStats;
      if (Array.isArray(data.vesselCallsByPort)) state.vesselCallsByPort = data.vesselCallsByPort;
      if (Array.isArray(data.corridorStats)) state.corridorStats = sanitizeCorridorStats(data.corridorStats);
      if (Array.isArray(data.canalQueues)) state.canalQueues = data.canalQueues;
      if (data.attacksLatest) state.attacksLatest = data.attacksLatest;
      if (Array.isArray(data.attacksRecent)) state.attacksRecent = data.attacksRecent;
      if (Array.isArray(data.ampuIncidents)) state.ampuIncidents = data.ampuIncidents;
      if (data.vesselDamageMonitor) state.vesselDamageMonitor = data.vesselDamageMonitor;
      if (data.opsReportingSync) state.opsSync = data.opsReportingSync;
      if (data.dataportMeta) state.dataportMeta = data.dataportMeta;
    }

    function parseKyivEventMs(s) {
      var m = String(s == null ? '' : s).trim().match(/^(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\D+(\d{1,2}):(\d{2})/);
      if (!m) return null;
      var now = kyivParts(new Date());
      var nowMs = Date.UTC(+now.year, +now.month - 1, +now.day, +now.hour, +now.minute);
      var year = m[3] ? +m[3] : +now.year;
      var ms = Date.UTC(year, +m[2] - 1, +m[1], +m[4], +m[5]);
      if (!m[3] && ms > nowMs + 183 * 864e5) ms = Date.UTC(year - 1, +m[2] - 1, +m[1], +m[4], +m[5]);
      return ms;
    }

    function getSarLatestInfo() {
      var latestTime = '', latestMs = 0;
      Object.keys(state.sarKpiDetails || {}).forEach(function (k) {
        ((state.sarKpiDetails[k] && state.sarKpiDetails[k].events) || []).forEach(function (ev) {
          var ms = parseKyivEventMs(ev.time);
          if (ms && ms > latestMs) { latestMs = ms; latestTime = ev.time; }
        });
      });
      var now = kyivParts(new Date());
      var nowMs = Date.UTC(+now.year, +now.month - 1, +now.day, +now.hour, +now.minute);
      var ageHours = latestMs ? Math.round((nowMs - latestMs) / 3600000) : null;
      return { latestTime: latestTime, ageHours: ageHours, isFresh24h: ageHours !== null && ageHours <= 24 };
    }

    function getUniqueSortedValues(list, fn) {
      var map = Object.create(null), out = [];
      for (var i = 0; i < (list || []).length; i++) {
        var v = String(fn(list[i]) || '').trim();
        if (v && !map[v]) { map[v] = true; out.push(v); }
      }
      out.sort().reverse();
      return out;
    }
    function getLatestPeriodInList(list) { var v = getUniqueSortedValues(list, function (x) { return x && (x.period || x.latest_date); }); return v.length ? v[0] : ''; }
    function getLatestDateInList(list) { var v = getUniqueSortedValues(list, function (x) { return x && (x.report_date || x.attack_date || x.latest_date); }); return v.length ? v[0] : ''; }

    function getMergedCanals() {
      var qById = Object.create(null);
      (state.canalQueues || []).forEach(function (q) { if (q && q.channel_id) qById[q.channel_id] = q; });
      return (state.channels || []).map(function (ch) {
        var q = qById[ch.id] || {};
        var isOpen = q.is_open !== null && q.is_open !== undefined ? Boolean(q.is_open) : (ch.statusType === 'open');
        var statusText = q.status_text || ch.statusLabel || (isOpen ? 'Відкрито' : 'Закрито');
        return {
          channel_id: ch.id, channel_name: q.channel_name || ch.name, is_open: isOpen, status_text: statusText,
          max_draft: q.max_draft || ch.maxDraft || '—', passed_24h: Number(q.passed_24h) || 0,
          queue_in: Number(q.queue_in) || 0, queue_out: Number(q.queue_out) || 0,
          queue_total: Number(q.queue_total) || ((Number(q.queue_in) || 0) + (Number(q.queue_out) || 0)),
          reason: (q.reason && q.reason !== '—') ? q.reason : (q.queue_note || ch.details || ch.mode || '—'),
          report_date: q.report_date || ''
        };
      });
    }

    function updateRatioBar(id, segs) {
      var el = $(id);
      if (!el) return;
      var sum = segs.reduce(function (a, b) { return a + (Number(b) || 0); }, 0);
      for (var i = 0; i < el.children.length && i < segs.length; i++) {
        el.children[i].style.width = (sum > 0 ? ((Number(segs[i]) || 0) / sum) * 100 : 0).toFixed(1) + '%';
      }
    }

    function setRing(id, part, total, color) {
      var btn = $(id) && $(id).closest('button');
      if (!btn) return;
      var ring = btn.querySelector('.ring');
      if (!ring) { ring = document.createElement('span'); ring.className = 'ring'; btn.appendChild(ring); }
      var pct = total ? Math.round(part / total * 100) : 0;
      ring.style.setProperty('--p', pct); ring.style.setProperty('--c', 'var(--' + color + ')'); ring.textContent = pct + '%';
    }

    function renderAll(recordTrends) {
      var s = state.sar;
      setText('sar-distress-24h', s.distress24h); setText('sar-distress-ytd', fmtNum(s.distressYtd));
      setText('sar-ops-24h', s.ops24h); setText('sar-ops-ytd', fmtNum(s.opsYtd));
      setText('sar-rescued-24h', s.rescued24h); setText('sar-rescued-ytd', fmtNum(s.rescuedYtd));
      setText('sar-escort-24h', s.escort24h); setText('sar-escort-ytd', fmtNum(s.escortYtd));
      setText('sar-safety-24h', s.safety24h); setText('sar-safety-ytd', fmtNum(s.safetyYtd));
      setText('sar-units-ratio', s.unitsOnDuty + ' / ' + s.unitsTotal);
      var uTot = Number(s.unitsTotal) || 1, uPct = Math.round(((Number(s.unitsOnDuty) || 0) / uTot) * 100);
      setText('sar-units-pct', uPct + '%');
      var uBar = $('sar-units-bar'); if (uBar) uBar.style.width = Math.min(100, uPct) + '%';

      var sarInfo = getSarLatestInfo(), pill = $('mprs-fresh-pill');
      if (pill) {
        pill.classList.toggle('stale', !sarInfo.isFresh24h);
        pill.textContent = sarInfo.latestTime
          ? ('Звіт: ' + sarInfo.latestTime + (sarInfo.isFresh24h ? '' : ' · поза 24 год'))
          : ('Дата БД: ' + (state.reportDate || '—'));
      }

      var ports = state.allPortsRegistry;
      var pO = ports.filter(function (p) { return p.status === 'open'; }).length;
      var pC = ports.filter(function (p) { return p.status === 'closed'; }).length;
      var pI = ports.filter(function (p) { return p.status === 'inactive'; }).length;
      setText('sec-ports-total', ports.length);
      setText('sec-ports-open', pO); setText('sec-ports-closed', pC); setText('sec-ports-inactive', pI);
      updateRatioBar('sec-ports-bar', [pO, pC, pI]);
      setRing('sec-ports-open', pO, ports.length, 'ok');
      setRing('sec-ports-closed', pC, ports.length, 'warning');
      setRing('sec-ports-inactive', pI, ports.length, 'mut');

      var facs = state.portFacilities;
      var fO = facs.filter(function (f) { return f.status === 'open'; }).length;
      var fI = facs.filter(function (f) { return f.status === 'inactive'; }).length;
      setText('sec-fac-total', facs.length);
      setText('sec-fac-open', fO); setText('sec-fac-inactive', fI);
      setText('sec-fac-open-hint', fmtPct(fO, facs.length) + ' від загалу');
      setText('sec-fac-inactive-hint', fmtPct(fI, facs.length) + ' від загалу');
      updateRatioBar('sec-fac-bar', [fO, fI]);
      setRing('sec-fac-open', fO, facs.length, 'ok'); setRing('sec-fac-inactive', fI, facs.length, 'mut');

      var acts = facs.filter(function (f) { return f.actValid; }).length;
      var pAct = facs.filter(function (f) { return f.planStatus === 'active'; }).length;
      var pIna = facs.filter(function (f) { return f.planStatus === 'inactive'; }).length;
      setText('sec-acts-count', acts); setText('sec-plans-active', pAct); setText('sec-plans-inactive', pIna);
      setRing('sec-acts-count', acts, facs.length, 'primary');
      setRing('sec-plans-active', pAct, facs.length, 'ok');
      setRing('sec-plans-inactive', pIna, facs.length, 'error');

      var vTot = Number(state.vesselsSummary.total) || 0, vIssc = Number(state.vesselsSummary.isscIssued) || 0;
      setText('sec-vessels-count', vTot); setText('sec-issc-count', vIssc);
      setText('sec-issc-hint', fmtPct(vIssc, vTot) + ' сертифіковано');
      updateRatioBar('sec-vessels-bar', [vIssc, Math.max(0, vTot - vIssc)]);
      setRing('sec-issc-count', vIssc, vTot, 'ok');

      var latestCargoPer = getLatestPeriodInList(state.portCargoStats);
      var cargoRows = latestCargoPer ? state.portCargoStats.filter(function (r) { return r.period === latestCargoPer; }) : state.portCargoStats;
      var odessaKt = 0, danubeKt = 0, oP = {}, dP = {};
      cargoRows.forEach(function (r) {
        var cl = classifyCluster(r.port_name, r.cluster_name), v = Number(r.total_kt) || 0;
        if (cl === 'Велика Одеса') { odessaKt += v; oP[r.port_name] = 1; }
        else if (cl === 'Дунайський кластер') { danubeKt += v; dP[r.port_name] = 1; }
      });
      var cDate = getLatestDateInList(cargoRows) || (state.dataportMeta && state.dataportMeta.cargoLatestDate) || latestCargoPer;
      setText('ext-cargo-period', cDate ? ('DataPort · зріз на ' + fmtUaDate(cDate)) : 'DataPort · немає даних');
      setText('ext-cargo-odessa', fmtKt(odessaKt)); setText('ext-cargo-danube', fmtKt(danubeKt));
      setText('ext-cargo-odessa-sub', 'тис. т · портів: ' + (Object.keys(oP).length || 3));
      setText('ext-cargo-danube-sub', 'тис. т · портів: ' + (Object.keys(dP).length || 3));
      updateRatioBar('ext-cargo-bar', [odessaKt, danubeKt]);

      var callsPer = getLatestPeriodInList(state.vesselCallsByPort);
      var callsRows = callsPer ? state.vesselCallsByPort.filter(function (r) { return r.period === callsPer; }) : state.vesselCallsByPort;
      var totCalls = 0, cO = 0, cD = 0;
      callsRows.forEach(function (r) {
        var cnt = Number(r.vessels_count) || 0; totCalls += cnt;
        var cl = classifyCluster(r.port_name, r.cluster_name);
        if (cl === 'Велика Одеса') cO += cnt; else if (cl === 'Дунайський кластер') cD += cnt;
      });
      var corrPer = getLatestPeriodInList(state.corridorStats);
      var corrRows = corrPer ? state.corridorStats.filter(function (r) { return r.period === corrPer; }) : state.corridorStats;
      var corrOdessa = corrRows.filter(function (r) { return classifyCluster(r.port_name) === 'Велика Одеса'; });
      var corrVessels = corrOdessa.reduce(function (a, r) { return a + (Number(r.vessels_count) || 0); }, 0);
      var corrKt = corrOdessa.reduce(function (a, r) { return a + (Number(r.total_kt) || 0); }, 0);

      var canals = getMergedCanals();
      var sulina = canals.find(function (c) { return c.channel_id === 'sulina'; });
      var bystre = canals.find(function (c) { return c.channel_id === 'bystre'; });
      var canDate = (bystre && bystre.report_date) || (sulina && sulina.report_date) || '';
      setText('ext-calls-sub', (callsPer ? ('Порти: ' + fmtUaDate(callsPer)) : '') + (canDate ? (' · Канали: ' + fmtUaDate(canDate)) : ''));
      setText('ext-calls-ports', fmtNum(totCalls)); setText('ext-calls-ports-sub', 'В.О: ' + cO + ' / Дун: ' + cD);
      setText('ext-calls-corridor', fmtNum(corrVessels)); setText('ext-calls-corridor-sub', fmtKt(corrKt) + ' тис. т · ' + fmtUaDate(corrPer));
      setText('ext-sulina-queue', String(sulina ? sulina.queue_total : 0));
      setText('ext-canals-sub', 'Бистре: ' + (bystre ? bystre.passed_24h : 0) + ' за добу');

      var atk = state.attacksLatest || {}, vdmSum = (state.vesselDamageMonitor && state.vesselDamageMonitor.summary) || null;
      var latestIncDate = getLatestDateInList(state.ampuIncidents);
      var latestIncRows = latestIncDate ? state.ampuIncidents.filter(function (x) { return String(x.report_date || '') === latestIncDate; }) : [];
      setText('ext-damage-sub',
        'Атаки: ' + (atk.attack_date ? fmtUaDate(atk.attack_date) : '—') +
        (vdmSum ? (' · VDM: ' + fmtUaDate(state.vesselDamageMonitor.asOfDate || '')) : '') +
        (latestIncDate ? (' · АМПУ: ' + fmtUaDate(latestIncDate)) : '')
      );
      setText('ext-dmg-objects', fmtNum(atk.objects_damaged || 0));
      setText('ext-dmg-objects-sub', 'Δ ' + fmtDelta(atk.delta_objects || 0));
      setText('ext-dmg-vessels', fmtNum(vdmSum ? vdmSum.totalIncidents : (atk.vessels_damaged || 0)));
      setText('ext-dmg-vessels-sub', vdmSum ? ('унік. ' + vdmSum.uniqueVessels + ' · повт. ' + vdmSum.repeatHits) : ('Δ ' + fmtDelta(atk.delta_vessels || 0)));
      setText('ext-dmg-casualties', fmtNum(vdmSum ? vdmSum.casualtiesTotal : (atk.casualties || 0)));
      setText('ext-dmg-casualties-sub', vdmSum ? ('загиб. ' + vdmSum.killed + ' · поран. ' + vdmSum.wounded) : 'DataPort');
      setText('ext-dmg-incidents', fmtNum(latestIncRows.length));
      setText('ext-dmg-incidents-sub', 'ПЗ неакт.: ' + fI);

      renderAmpuLists(canals);
      renderAttention(canals);
      if (recordTrends) evaluateAndSaveTrends();
      updateSyncStatusUI();
      fitScreen();
    }

    function renderAmpuLists(canals) {
      var limited = state.operatingPorts.filter(function (p) { return p.statusType !== 'unrestricted' && p.statusType !== 'open'; });
      var openCh = canals.filter(function (c) { return c.is_open; }).length;
      setText('ampu-summary',
        'Портів: ' + state.operatingPorts.length +
        (limited.length ? (' · Обмеження: ' + limited.map(function (p) { return p.name.replace(/МТП\s*/g, ''); }).join(', ')) : ' · Усі штатно') +
        ' · Каналів відкрито ' + openCh + '/' + canals.length
      );
      setText('operating-ports-heading', 'Діючі порти (' + state.operatingPorts.length + ')');
      setText('channels-heading', 'Канали та коридор (' + canals.length + ')');

      var opEl = $('operating-ports-list');
      if (opEl) {
        var f1 = document.createDocumentFragment();
        state.operatingPorts.forEach(function (p) {
          var b = document.createElement('button'); b.type = 'button'; b.className = 'list-row-btn';
          b.setAttribute('data-action', 'op-port'); b.setAttribute('data-id', p.id);
          var bc = (p.statusType === 'unrestricted' || p.statusType === 'open') ? 'badge-sage' : (p.statusType === 'closed' ? 'badge-error' : 'badge-amber');
          b.innerHTML = '<div class="row-main"><span class="row-name">' + esc(p.name) + '</span><span class="row-meta">' + esc(p.format) + '</span></div><span class="badge ' + bc + '">' + esc(p.statusLabel) + '</span>';
          f1.appendChild(b);
        });
        opEl.replaceChildren(f1);
      }
      var chEl = $('channels-list');
      if (chEl) {
        var f2 = document.createDocumentFragment();
        canals.forEach(function (c) {
          var b = document.createElement('button'); b.type = 'button'; b.className = 'list-row-btn';
          b.setAttribute('data-action', 'channel'); b.setAttribute('data-id', c.channel_id);
          b.innerHTML = '<div class="row-main"><span class="row-name">' + esc(c.channel_name) + '</span><span class="row-meta">' + esc(c.reason) + '</span></div><span class="badge ' + (c.is_open ? 'badge-sage' : 'badge-error') + '">' + esc(c.status_text) + '</span>';
          f2.appendChild(b);
        });
        chEl.replaceChildren(f2);
      }
    }

    function renderAttention(canals) {
      var closed = canals.filter(function (c) { return !c.is_open; }).length;
      var limited = state.operatingPorts.filter(function (p) { return p.statusType !== 'unrestricted' && p.statusType !== 'open'; }).length;
      var plans = state.portFacilities.filter(function (f) { return f.planStatus === 'inactive'; }).length;
      var noIssc = Math.max(0, (Number(state.vesselsSummary.total) || 0) - (Number(state.vesselsSummary.isscIssued) || 0));
      var sulina = canals.find(function (c) { return c.channel_id === 'sulina'; });
      var latestIncDate = getLatestDateInList(state.ampuIncidents);
      var incCnt = latestIncDate ? state.ampuIncidents.filter(function (x) { return x.report_date === latestIncDate; }).length : 0;

      var items = [
        [closed, 'Закриті канали', 'error', 'toggleAmpu(true)'],
        [sulina ? sulina.queue_total : 0, 'Черга Суліни', 'warning', "openVesselCallsModal('canals')"],
        [limited, 'Порти з обмеженнями', 'warning', 'toggleAmpu(true)'],
        [incCnt, 'Інциденти АМПУ', 'warning', "openDamageRegistryModal('incidents')"],
        [plans, 'Недіючі PFSP', 'error', "openSecurityDocsModal('inactive_plans')"],
        [noIssc, 'Без ISSC', 'warning', 'openVesselsModal()']
      ].filter(function (i) { return i[0] > 0; });

      var nav = $('attention');
      if (!nav) return;
      var frag = document.createDocumentFragment();
      var lbl = document.createElement('b'); lbl.className = 't';
      lbl.textContent = items.length ? 'Потребує уваги' : 'Відхилень немає';
      frag.appendChild(lbl);
      items.forEach(function (i) {
        var b = document.createElement('button'); b.type = 'button'; b.className = 'att';
        b.style.setProperty('--c', 'var(--' + i[2] + ')'); b.setAttribute('onclick', i[3]);
        b.innerHTML = '<strong>' + i[0] + '</strong><span>' + i[1] + '</span>';
        frag.appendChild(b);
      });
      nav.replaceChildren(frag);
    }

    function evaluateAndSaveTrends() {
      var snap = {
        'sar.distress24h': Number(state.sar.distress24h) || 0, 'sar.ops24h': Number(state.sar.ops24h) || 0,
        'sar.rescued24h': Number(state.sar.rescued24h) || 0, 'sar.escort24h': Number(state.sar.escort24h) || 0,
        'sar.safety24h': Number(state.sar.safety24h) || 0, 'sar.unitsOnDuty': Number(state.sar.unitsOnDuty) || 0,
        'sec.portsOpen': state.allPortsRegistry.filter(function (p) { return p.status === 'open'; }).length,
        'sec.portsClosed': state.allPortsRegistry.filter(function (p) { return p.status === 'closed'; }).length,
        'sec.portsInactive': state.allPortsRegistry.filter(function (p) { return p.status === 'inactive'; }).length,
        'sec.facOpen': state.portFacilities.filter(function (f) { return f.status === 'open'; }).length,
        'sec.facInactive': state.portFacilities.filter(function (f) { return f.status === 'inactive'; }).length,
        'sec.actsCount': state.portFacilities.filter(function (f) { return f.actValid; }).length,
        'sec.plansActive': state.portFacilities.filter(function (f) { return f.planStatus === 'active'; }).length,
        'sec.plansInactive': state.portFacilities.filter(function (f) { return f.planStatus === 'inactive'; }).length,
        'sec.vesselsTotal': Number(state.vesselsSummary.total) || 0,
        'sec.vesselsIssc': Number(state.vesselsSummary.isscIssued) || 0
      };
      var now = Date.now();
      Object.keys(snap).forEach(function (k) {
        var v = snap[k], e = state.metricHistory[k];
        if (!e) state.metricHistory[k] = { current: v, previous: v, trend: 'flat', changedAt: 0 };
        else if (v !== e.current) state.metricHistory[k] = { current: v, previous: e.current, trend: v > e.current ? 'up' : 'down', changedAt: now };
        else if (e.trend !== 'flat' && (now - e.changedAt > 300000)) { e.trend = 'flat'; e.previous = v; }
      });
      IdbStore.set('metricHistory', state.metricHistory);

      Object.keys(TREND_DOM_MAP).forEach(function (k) {
        var el = $(TREND_DOM_MAP[k]); if (!el) return;
        var e = state.metricHistory[k] || { trend: 'flat', current: 0, previous: 0 };
        var cls = e.trend === 'up' ? 'trend-up' : (e.trend === 'down' ? 'trend-down' : 'trend-flat');
        var svg = e.trend === 'up'
          ? '<svg viewBox="0 0 16 16" fill="none"><path d="M8 13V3M8 3L4 7M8 3L12 7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
          : (e.trend === 'down'
            ? '<svg viewBox="0 0 16 16" fill="none"><path d="M8 3V13M8 13L4 9M8 13L12 9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            : '<svg viewBox="0 0 16 16" fill="none"><path d="M3 8H13" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>');
        el.innerHTML = '<span class="trend-pill ' + cls + '" title="' + e.previous + ' → ' + e.current + '">' + svg + '</span>';
      });
    }

    function renderVirtualizedTable(container, headersHtml, rowsData, rowRenderFn, emptyTitle, emptyDesc, prefixHtml) {
      if (!container) return;
      if (!rowsData || !rowsData.length) {
        container.innerHTML = (prefixHtml || '') + '<div class="empty-state"><strong>' + esc(emptyTitle) + '</strong><span>' + esc(emptyDesc) + '</span></div>';
        return;
      }
      if (rowsData.length <= 45) {
        container.innerHTML = (prefixHtml || '') + '<table class="data-table"><thead><tr>' + headersHtml + '</tr></thead><tbody>' + rowsData.map(rowRenderFn).join('') + '</tbody></table>';
        return;
      }
      var ROW_H = 38, BUFFER = 8;
      container.innerHTML = (prefixHtml || '') + '<div class="vscroll-wrap" id="vscroll-box"><table class="data-table"><thead><tr>' + headersHtml + '</tr></thead><tbody id="vscroll-body"></tbody></table></div>';
      var box = $('vscroll-box'), tbody = $('vscroll-body');
      var colSpan = (headersHtml.match(/<th\b/g) || []).length || 5;
      var lastS = -1, lastE = -1;
      function paint() {
        var s = Math.max(0, Math.floor(box.scrollTop / ROW_H) - BUFFER);
        var e = Math.min(rowsData.length, s + Math.ceil((box.clientHeight || 420) / ROW_H) + BUFFER * 2);
        if (s === lastS && e === lastE) return;
        lastS = s; lastE = e;
        var html = s > 0 ? '<tr style="height:' + (s * ROW_H) + 'px"><td colspan="' + colSpan + '" style="padding:0;border:0"></td></tr>' : '';
        for (var i = s; i < e; i++) html += rowRenderFn(rowsData[i], i);
        var bot = (rowsData.length - e) * ROW_H;
        if (bot > 0) html += '<tr style="height:' + bot + 'px"><td colspan="' + colSpan + '" style="padding:0;border:0"></td></tr>';
        tbody.innerHTML = html;
      }
      var ticking = false;
      box.addEventListener('scroll', function () {
        if (!ticking) { ticking = true; requestAnimationFrame(function () { ticking = false; paint(); }); }
      });
      paint();
    }

    function showModalShell(title, subtitle, showToolbar, showPeriod) {
      setText('modal-title', title); setText('modal-subtitle', subtitle);
      $('modal-toolbar').style.display = showToolbar ? 'flex' : 'none';
      $('modal-period-group').style.display = showPeriod ? 'flex' : 'none';
      $('modal-search-input').value = state.modalSearch;
      $('modal-backdrop').classList.add('open');
    }
    function closeModal() { $('modal-backdrop').classList.remove('open'); state.modalMode = null; }
    function handleBackdropClick(ev) { if (ev.target && ev.target.id === 'modal-backdrop') closeModal(); }
    function onModalSearch(v) { state.modalSearch = (v || '').trim().toLowerCase(); renderActiveModalBody(); }
    function onModalPeriodChange(v) { state.modalPeriod = v || '__latest__'; renderActiveModalBody(); }

    function populatePeriodSelect(values, allLabel) {
      var sel = $('modal-period-select'), grp = $('modal-period-group');
      if (!values || !values.length) { grp.style.display = 'none'; return ''; }
      grp.style.display = 'flex';
      var latest = values[0];
      var html = '<option value="__latest__">Актуальна: ' + esc(fmtUaDate(latest)) + '</option>';
      values.forEach(function (v) { html += '<option value="' + esc(v) + '">' + esc(fmtUaDate(v)) + '</option>'; });
      if (allLabel) html += '<option value="__all__">' + esc(allLabel) + '</option>';
      sel.innerHTML = html;
      if (state.modalPeriod !== '__latest__' && state.modalPeriod !== '__all__' && values.indexOf(state.modalPeriod) === -1) state.modalPeriod = '__latest__';
      sel.value = state.modalPeriod;
      return state.modalPeriod === '__latest__' ? latest : state.modalPeriod;
    }

    function renderTabs(tabs) {
      var frag = document.createDocumentFragment();
      tabs.forEach(function (t) {
        var b = document.createElement('button'); b.type = 'button';
        b.className = 'tab-btn' + (state.modalFilter === t.key ? ' active' : '');
        b.setAttribute('data-filter', t.key); b.textContent = t.label;
        frag.appendChild(b);
      });
      $('modal-tabs').replaceChildren(frag);
    }

    function matchesQ(fields, q) { return !q || fields.some(function (f) { return String(f || '').toLowerCase().indexOf(q) !== -1; }); }

    function openSarKpiModal(kpiKey) {
      var item = state.sarKpiDetails[kpiKey]; if (!item) return;
      state.modalMode = 'detail';
      var today = formatDateNow();
      showModalShell(item.title || 'Журнал КП «МПРС»', 'Дата звернення: ' + today + ' ' + formatTimeNow().slice(0, 5), false, false);
      var allEvents = Array.isArray(item.events) ? item.events : [];
      var now = kyivParts(new Date()), nowMs = Date.UTC(+now.year, +now.month - 1, +now.day, +now.hour, +now.minute);
      var recent24 = allEvents.filter(function (ev) {
        var ms = parseKyivEventMs(ev && ev.time);
        return ms !== null && (nowMs - ms) <= 24 * 3600 * 1000 && (ms - nowMs) <= 3600 * 1000;
      });
      var toShow = recent24.length ? recent24 : allEvents;
      var prefix = (!recent24.length && allEvents.length)
        ? '<div class="notice-banner">За поточну добу (<strong>' + esc(today) + '</strong>) нових записів не надходило. Показано останній зафіксований звіт зміни (<strong>' + esc(allEvents[0].time) + '</strong>), показники якого відображено на картці.</div>'
        : '';
      renderVirtualizedTable($('modal-body'), '<th>Час звіту</th><th>Судно / Звіт</th><th>Район</th><th>Зміст</th><th>Статус</th>', toShow, function (ev) {
        return '<tr><td style="white-space:nowrap">' + esc(ev.time) + '</td><td><strong>' + esc(ev.vessel) + '</strong></td><td>' + esc(ev.channel) + '</td><td>' + esc(ev.action) + '</td><td><span class="badge badge-sage">' + esc(ev.status) + '</span></td></tr>';
      }, 'Журнал порожній', 'Немає записів.', prefix);
      setText('modal-footer-left', 'Записів: ' + toShow.length);
      setText('modal-footer-right', 'Дата звернення: ' + state.lastSyncStamp);
    }

    function openSarDetailsModal() {
      state.modalMode = 'detail';
      showModalShell('Сили та засоби КП «МПРС»', 'На чергуванні: ' + state.sar.unitsOnDuty + ' із ' + state.sar.unitsTotal, false, false);
      renderVirtualizedTable($('modal-body'), '<th>Одиниця</th><th>Базування</th><th>Статус</th><th>Готовність</th>', state.sarUnits, function (u) {
        return '<tr><td><strong>' + esc(u.unit) + '</strong></td><td>' + esc(u.base) + '</td><td><span class="badge ' + (u.status === 'На чергуванні' ? 'badge-sage' : 'badge-muted') + '">' + esc(u.status) + '</span></td><td>' + esc(u.readiness) + '</td></tr>';
      }, 'Немає даних', 'Порожньо.');
      setText('modal-footer-left', 'Одиниць: ' + state.sarUnits.length);
    }

    function openVesselsModal() {
      state.modalMode = 'detail';
      showModalShell('Конвенційні судна та ISSC', 'Загалом: ' + state.vesselsSummary.total + ' · ISSC: ' + state.vesselsSummary.isscIssued, false, false);
      renderVirtualizedTable($('modal-body'), '<th>Категорія</th><th class="num-cell">Суден</th><th class="num-cell">ISSC</th><th class="num-cell">%</th><th>Примітка</th>', state.vesselBreakdown, function (v) {
        return '<tr><td><strong>' + esc(v.category) + '</strong></td><td class="num-cell">' + v.total + '</td><td class="num-cell">' + v.issc + '</td><td class="num-cell">' + fmtPct(v.issc, v.total) + '</td><td>' + esc(v.note) + '</td></tr>';
      }, 'Немає даних', 'Порожньо.');
    }

    function openOperatingPortDetail(id) {
      var p = state.operatingPorts.find(function (x) { return x.id === id; }); if (!p) return;
      state.modalMode = 'detail';
      showModalShell(p.name + ' (' + p.locode + ')', 'ДП «АМПУ» · ' + p.statusLabel, false, false);
      $('modal-body').innerHTML =
        '<div class="detail-grid">' +
          '<div class="detail-card"><span class="field-label">Статус</span><strong>' + esc(p.statusLabel) + '</strong></div>' +
          '<div class="detail-card"><span class="field-label">Режим</span><strong>' + esc(p.format) + '</strong></div>' +
          '<div class="detail-card"><span class="field-label">Причали</span><strong>' + esc(p.berthsActive) + '</strong></div>' +
          '<div class="detail-card"><span class="field-label">Макс. осадка</span><strong>' + esc(p.draftMax) + '</strong></div>' +
        '</div><div class="detail-card"><span class="field-label">Примітка</span><p>' + esc(p.note) + '</p></div>';
      setText('modal-footer-left', p.locode);
    }

    function openChannelDetail(id) {
      var c = getMergedCanals().find(function (x) { return x.channel_id === id; }); if (!c) return;
      state.modalMode = 'detail';
      showModalShell(c.channel_name, 'Режим судноплавства · ' + c.status_text, false, false);
      $('modal-body').innerHTML =
        '<div class="detail-grid">' +
          '<div class="detail-card"><span class="field-label">Статус</span><span class="badge ' + (c.is_open ? 'badge-sage' : 'badge-error') + '">' + esc(c.status_text) + '</span></div>' +
          '<div class="detail-card"><span class="field-label">Осадка</span><strong>' + esc(c.max_draft) + '</strong></div>' +
          '<div class="detail-card"><span class="field-label">Прохід / Черга</span><strong>' + c.passed_24h + ' / ' + c.queue_total + '</strong></div>' +
        '</div><div class="detail-card"><span class="field-label">Опис</span><p>' + esc(c.reason) + '</p></div>';
      setText('modal-footer-left', c.channel_id);
    }

    function openPortsModal(f) { state.modalMode = 'ports'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Реєстр морських портів', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openFacilitiesModal(f) { state.modalMode = 'facilities'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Портові засоби (ISPS)', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openSecurityDocsModal(f) { state.modalMode = 'docs'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Акти SoCPF та плани PFSP', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openCargoStatsModal(f) { state.modalMode = 'ext_cargo'; state.modalFilter = f || 'all'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Перевалка вантажів (DataPort)', 'Дата звернення: ' + formatDateNow(), true, true); renderActiveModalBody(); }
    function openVesselCallsModal(f) { state.modalMode = 'ext_calls'; state.modalFilter = f || 'ports'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Суднозаходи, Коридор та канали', 'Дата звернення: ' + formatDateNow(), true, true); renderActiveModalBody(); }
    function openDamageRegistryModal(f) { state.modalMode = 'ext_damage'; state.modalFilter = f || 'vdm'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Уражена інфраструктура та судна', 'VesselDamageMonitor · DataPort · АМПУ · ISPS', true, true); renderActiveModalBody(); }

    function exportVdmCsv(rows) {
      var cols = ['Дата', 'Судно', 'IMO', 'Прапор', 'Флот', 'Порт', 'Кластер', 'Статус', 'Засіб', 'Загиблих', 'Поранених', 'Зниклих', 'Повторно'];
      var csv = [cols.join(';')].concat(rows.map(function (r) {
        return [r.date, r.vessel, r.imo, r.flag, r.fleetType, r.port, r.region, r.status, r.weapon, r.killed, r.wounded, r.missing, r.isRepeat ? 'Так' : 'Ні']
          .map(function (x) { return '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"'; }).join(';');
      })).join('\n');
      var a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' }));
      a.download = 'vdm-incidents-' + formatDateNow() + '.csv';
      a.click();
    }

    function renderActiveModalBody() {
      var q = state.modalSearch, body = $('modal-body');

      if (state.modalMode === 'ports') {
        populatePeriodSelect([], null);
        var ports = state.allPortsRegistry;
        renderTabs([
          { key: 'all', label: 'Усі (' + ports.length + ')' },
          { key: 'open', label: 'Відкриті (' + ports.filter(function (p) { return p.status === 'open'; }).length + ')' },
          { key: 'closed', label: 'Закриті (' + ports.filter(function (p) { return p.status === 'closed'; }).length + ')' },
          { key: 'inactive', label: 'Неактивні (' + ports.filter(function (p) { return p.status === 'inactive'; }).length + ')' }
        ]);
        var fp = ports.filter(function (p) { return (state.modalFilter === 'all' || p.status === state.modalFilter) && matchesQ([p.name, p.locode, p.basin], q); });
        renderVirtualizedTable(body, '<th>Порт</th><th>Код</th><th>Басейн</th><th>Статус</th><th class="num-cell">ПЗ</th><th>Примітка</th>', fp, function (p) {
          var bc = p.status === 'open' ? 'badge-sage' : (p.status === 'closed' ? 'badge-amber' : 'badge-muted');
          return '<tr><td><strong>' + esc(p.name) + '</strong></td><td>' + esc(p.locode) + '</td><td>' + esc(p.basin) + '</td><td><span class="badge ' + bc + '">' + esc(p.statusLabel) + '</span></td><td class="num-cell">' + p.facilities + '</td><td>' + esc(p.note) + '</td></tr>';
        }, 'Нічого не знайдено', 'Змініть запит.');
        setText('modal-footer-left', 'Портів: ' + fp.length);
      } else if (state.modalMode === 'facilities' || state.modalMode === 'docs') {
        populatePeriodSelect([], null);
        var facs = state.portFacilities;
        renderTabs(state.modalMode === 'facilities' ? [
          { key: 'all', label: 'Усі (' + facs.length + ')' },
          { key: 'open', label: 'Відкриті (' + facs.filter(function (f) { return f.status === 'open'; }).length + ')' },
          { key: 'inactive', label: 'Неактивні (' + facs.filter(function (f) { return f.status === 'inactive'; }).length + ')' }
        ] : [
          { key: 'all', label: 'Усі (' + facs.length + ')' },
          { key: 'acts', label: 'Акти SoCPF (' + facs.filter(function (f) { return f.actValid; }).length + ')' },
          { key: 'active_plans', label: 'Діючі PFSP (' + facs.filter(function (f) { return f.planStatus === 'active'; }).length + ')' },
          { key: 'inactive_plans', label: 'Недіючі PFSP (' + facs.filter(function (f) { return f.planStatus === 'inactive'; }).length + ')' }
        ]);
        var ff = facs.filter(function (f) {
          var ok = state.modalFilter === 'all' ||
            (state.modalMode === 'facilities' && f.status === state.modalFilter) ||
            (state.modalFilter === 'acts' && f.actValid) ||
            (state.modalFilter === 'active_plans' && f.planStatus === 'active') ||
            (state.modalFilter === 'inactive_plans' && f.planStatus === 'inactive');
          return ok && matchesQ([f.id, f.name, f.port, f.actCode], q);
        });
        renderVirtualizedTable(body, '<th>ID</th><th>Портовий засіб</th><th>Порт</th><th>Статус</th><th>Акт SoCPF</th><th>План PFSP</th>', ff, function (f) {
          return '<tr><td>' + esc(f.id) + '</td><td><strong>' + esc(f.name) + '</strong></td><td>' + esc(f.port) + '</td><td><span class="badge ' + (f.status === 'open' ? 'badge-sage' : 'badge-muted') + '">' + esc(f.statusLabel) + '</span></td><td>' + esc(f.actCode) + '</td><td><span class="badge ' + (f.planStatus === 'active' ? 'badge-cyan' : 'badge-error') + '">' + esc(f.planLabel) + '</span></td></tr>';
        }, 'Нічого не знайдено', 'Змініть фільтр.');
        setText('modal-footer-left', 'Записів: ' + ff.length);
      } else if (state.modalMode === 'ext_cargo') {
        renderTabs([{ key: 'all', label: 'Усі порти' }, { key: 'great_odessa', label: 'Велика Одеса' }, { key: 'danube', label: 'Дунайський кластер' }]);
        var cPer = populatePeriodSelect(getUniqueSortedValues(state.portCargoStats, function (r) { return r.period; }), 'Усі періоди');
        var fc = state.portCargoStats.filter(function (r) {
          var cl = classifyCluster(r.port_name, r.cluster_name);
          return (!cPer || cPer === '__all__' || r.period === cPer) &&
            (state.modalFilter === 'all' || (state.modalFilter === 'great_odessa' && cl === 'Велика Одеса') || (state.modalFilter === 'danube' && cl === 'Дунайський кластер')) &&
            matchesQ([r.port_name, cl, r.period], q);
        });
        renderVirtualizedTable(body, '<th>Період</th><th>Порт</th><th>Кластер</th><th class="num-cell">Всього, тис. т</th><th class="num-cell">Експорт</th><th class="num-cell">Імпорт</th><th class="num-cell">Зернові</th>', fc, function (r) {
          return '<tr><td>' + esc(fmtUaDate(r.period)) + '</td><td><strong>' + esc(r.port_name) + '</strong></td><td>' + esc(classifyCluster(r.port_name, r.cluster_name)) + '</td><td class="num-cell"><strong>' + fmtKt(r.total_kt) + '</strong></td><td class="num-cell">' + fmtKt(r.export_kt) + '</td><td class="num-cell">' + fmtKt(r.import_kt) + '</td><td class="num-cell">' + fmtKt(r.grain_kt) + '</td></tr>';
        }, 'Немає даних', 'Оберіть інший період.');
        setText('modal-footer-left', 'Записів: ' + fc.length);
      } else if (state.modalMode === 'ext_calls') {
        renderTabs([{ key: 'ports', label: 'Суднозаходи по портах' }, { key: 'corridor', label: 'Коридор (Велика Одеса)' }, { key: 'canals', label: 'Суліна · Бистре · Канали' }]);
        if (state.modalFilter === 'ports') {
          var pPer = populatePeriodSelect(getUniqueSortedValues(state.vesselCallsByPort, function (r) { return r.period; }), 'Усі періоди');
          var fp2 = state.vesselCallsByPort.filter(function (r) { return (!pPer || pPer === '__all__' || r.period === pPer) && matchesQ([r.port_name, r.period], q); });
          renderVirtualizedTable(body, '<th>Період</th><th>Порт</th><th>Кластер</th><th class="num-cell">Суднозаходів</th>', fp2, function (r) {
            return '<tr><td>' + esc(fmtUaDate(r.period)) + '</td><td><strong>' + esc(r.port_name) + '</strong></td><td>' + esc(classifyCluster(r.port_name, r.cluster_name)) + '</td><td class="num-cell"><strong>' + r.vessels_count + '</strong></td></tr>';
          }, 'Немає даних', 'Немає записів.');
          setText('modal-footer-left', 'Записів: ' + fp2.length);
        } else if (state.modalFilter === 'corridor') {
          var corrPer = populatePeriodSelect(getUniqueSortedValues(state.corridorStats, function (r) { return r.period; }), 'Усі періоди');
          var fcorr = state.corridorStats.filter(function (r) { return (!corrPer || corrPer === '__all__' || r.period === corrPer) && matchesQ([r.port_name, r.period], q); });
          renderVirtualizedTable(body, '<th>Порт</th><th>Кластер</th><th>Період</th><th class="num-cell">Суден</th><th class="num-cell">Всього, тис. т</th><th class="num-cell">Зерно, тис. т</th>', fcorr, function (r) {
            return '<tr><td><strong>' + esc(r.port_name) + '</strong></td><td>' + esc(classifyCluster(r.port_name)) + '</td><td>' + esc(fmtUaDate(r.period)) + '</td><td class="num-cell">' + r.vessels_count + '</td><td class="num-cell"><strong>' + fmtKt(r.total_kt) + '</strong></td><td class="num-cell">' + fmtKt(r.grain_kt) + '</td></tr>';
          }, 'Немає даних', 'Порожньо.');
          setText('modal-footer-left', 'Записів: ' + fcorr.length);
        } else {
          populatePeriodSelect([], null);
          var canals = getMergedCanals().filter(function (c) { return matchesQ([c.channel_name, c.status_text, c.reason], q); });
          renderVirtualizedTable(body, '<th>Канал / Шлях</th><th>Статус</th><th class="num-cell">Прохід (24г)</th><th class="num-cell">Вх / Вих</th><th class="num-cell">Черга</th><th>Примітка</th>', canals, function (c) {
            return '<tr><td><strong>' + esc(c.channel_name) + '</strong></td><td><span class="badge ' + (c.is_open ? 'badge-sage' : 'badge-error') + '">' + esc(c.status_text) + '</span></td><td class="num-cell">' + c.passed_24h + '</td><td class="num-cell">' + c.queue_in + ' / ' + c.queue_out + '</td><td class="num-cell"><strong>' + c.queue_total + '</strong></td><td>' + esc(c.reason) + '</td></tr>';
          }, 'Немає даних', 'Порожньо.');
          setText('modal-footer-left', 'Каналів: ' + canals.length);
        }
      } else if (state.modalMode === 'ext_damage') {
        var vdm = state.vesselDamageMonitor;
        var vdmCount = (vdm && vdm.incidents) ? vdm.incidents.length : 0;
        renderTabs([
          { key: 'vdm', label: 'VesselDamageMonitor (' + vdmCount + ')' },
          { key: 'attacks', label: 'Атаки · DataPort (' + state.attacksRecent.length + ')' },
          { key: 'incidents', label: 'АМПУ (' + state.ampuIncidents.length + ')' },
          { key: 'isps_inactive', label: 'ПЗ ISPS (' + state.portFacilities.filter(function (f) { return f.status === 'inactive'; }).length + ')' }
        ]);
        if (state.modalFilter === 'vdm') {
          populatePeriodSelect([], null);
          if (!vdm || !vdm.incidents || !vdm.incidents.length) {
            body.innerHTML = '<div class="notice-banner"><strong>VesselDamageMonitor не підключено або не містить записів</strong><div>Вкажіть URL та Anon Key БД проєкту <code>miwt-dmvvt-ua/VesselDamageMonitor</code> у <b>Налаштуваннях</b> (або змінні <code>VDM_SUPABASE_URL</code> / <code>VDM_SUPABASE_ANON_KEY</code> у GitHub Secrets).</div></div>';
            setText('modal-footer-left', 'VDM: очікування підключення');
          } else {
            var years = getUniqueSortedValues(vdm.incidents, function (x) { return x.year; });
            var regions = getUniqueSortedValues(vdm.incidents, function (x) { return x.region; });
            var fInc = vdm.incidents.filter(function (r) {
              if (state.vdmFilter.year !== 'all' && r.year !== state.vdmFilter.year) return false;
              if (state.vdmFilter.region !== 'all' && r.region !== state.vdmFilter.region) return false;
              if (state.vdmFilter.onlyCas && (r.casualties || 0) <= 0) return false;
              if (state.vdmFilter.onlyRepeat && !r.isRepeat) return false;
              return matchesQ([r.vessel, r.imo, r.port, r.region, r.weapon, r.status, r.flag], q);
            });
            var sm = vdm.summary || {}, topP = (vdm.topPorts || []).slice(0, 6), maxP = topP.length ? topP[0].count : 1;
            var dyn = vdm.yearlyDynamics || [], maxY = dyn.reduce(function (m, x) { return Math.max(m, x.total || 0); }, 1);
            var prefix =
              '<div class="detail-grid">' +
                '<div class="detail-card"><span class="field-label">Усього інцидентів</span><strong style="font-size:1.35rem">' + fmtNum(sm.totalIncidents) + '</strong><span class="field-label">Унік.: ' + sm.uniqueVessels + ' · Повт.: ' + sm.repeatHits + '</span></div>' +
                '<div class="detail-card"><span class="field-label">Торговельний флот</span><strong style="font-size:1.35rem;color:var(--ok)">' + fmtNum(sm.commercialFleet) + '</strong><span class="field-label">В рейсі: ' + fmtPct(sm.commercialDeparted, sm.commercialFleet) + '</span></div>' +
                '<div class="detail-card"><span class="field-label">Затонулі / На ґрунті</span><strong style="font-size:1.35rem;color:var(--error)">' + fmtNum(sm.sunkOrGrounded) + '</strong><span class="field-label">IMO Very Serious: ' + sm.verySeriousImo + '</span></div>' +
                '<div class="detail-card"><span class="field-label">Постраждалі</span><strong style="font-size:1.35rem;color:var(--warning)">' + fmtNum(sm.casualtiesTotal) + '</strong><span class="field-label">Загибл.: ' + sm.killed + ' · Поран.: ' + sm.wounded + ' · Зникл.: ' + sm.missing + '</span></div>' +
              '</div>' +
              '<div class="vdm-bars">' +
                '<div class="vdm-bar-card"><h4>Динаміка уражень</h4>' + dyn.map(function (d) { return '<div class="vdm-bar-row"><span>' + esc(d.year) + '</span><div class="vdm-bar-track"><div class="vdm-bar-fill" style="width:' + Math.round((d.total / maxY) * 100) + '%"></div></div><strong>' + d.total + '</strong></div>'; }).join('') + '</div>' +
                '<div class="vdm-bar-card"><h4>Топ портів / акваторій</h4>' + topP.map(function (p) { return '<div class="vdm-bar-row"><span>' + esc(p.port) + '</span><div class="vdm-bar-track"><div class="vdm-bar-fill" style="width:' + Math.round((p.count / maxP) * 100) + '%"></div></div><strong>' + p.count + '</strong></div>'; }).join('') + '</div>' +
              '</div>' +
              '<div class="vdm-filters">' +
                '<select id="vdm-yr"><option value="all">Усі роки</option>' + years.map(function (y) { return '<option value="' + esc(y) + '"' + (state.vdmFilter.year === y ? ' selected' : '') + '>' + esc(y) + '</option>'; }).join('') + '</select>' +
                '<select id="vdm-reg"><option value="all">Усі регіони</option>' + regions.map(function (r) { return '<option value="' + esc(r) + '"' + (state.vdmFilter.region === r ? ' selected' : '') + '>' + esc(r) + '</option>'; }).join('') + '</select>' +
                '<label class="vdm-chk"><input type="checkbox" id="vdm-cas"' + (state.vdmFilter.onlyCas ? ' checked' : '') + '>Лише з постраждалими</label>' +
                '<label class="vdm-chk"><input type="checkbox" id="vdm-rep"' + (state.vdmFilter.onlyRepeat ? ' checked' : '') + '>Повторно уражені</label>' +
                '<button type="button" class="btn-control" id="vdm-csv-btn" style="margin-left:auto">Експорт CSV</button>' +
              '</div>';
            renderVirtualizedTable(body, '<th>Дата</th><th>Судно</th><th>IMO / Прапор</th><th>Порт / Регіон</th><th>Засіб</th><th>Статус</th><th class="num-cell">Постр.</th>', fInc, function (r) {
              return '<tr><td style="white-space:nowrap">' + esc(fmtUaDate(r.date)) + '</td><td><strong>' + esc(r.vessel) + '</strong>' + (r.isRepeat ? ' <span class="badge badge-amber">повтор</span>' : '') + '</td><td>' + esc((r.imo || '—') + ' · ' + (r.flag || '—')) + '</td><td>' + esc(r.port) + '</td><td>' + esc(r.weapon) + '</td><td>' + esc(r.status) + '</td><td class="num-cell">' + (r.casualties || 0) + '</td></tr>';
            }, 'Записів не знайдено', 'Змініть фільтри.', prefix);
            $('vdm-yr').onchange = function (e) { state.vdmFilter.year = e.target.value; renderActiveModalBody(); };
            $('vdm-reg').onchange = function (e) { state.vdmFilter.region = e.target.value; renderActiveModalBody(); };
            $('vdm-cas').onchange = function (e) { state.vdmFilter.onlyCas = e.target.checked; renderActiveModalBody(); };
            $('vdm-rep').onchange = function (e) { state.vdmFilter.onlyRepeat = e.target.checked; renderActiveModalBody(); };
            $('vdm-csv-btn').onclick = function () { exportVdmCsv(fInc); };
            setText('modal-footer-left', 'VesselDamageMonitor: показано ' + fInc.length + ' з ' + vdmCount);
          }
        } else if (state.modalFilter === 'attacks') {
          var aDate = populatePeriodSelect(getUniqueSortedValues(state.attacksRecent, function (a) { return a.attack_date; }), 'Усі дати');
          var fa = state.attacksRecent.filter(function (a) { return (!aDate || aDate === '__all__' || a.attack_date === aDate) && matchesQ([a.attack_date], q); });
          renderVirtualizedTable(body, '<th>Дата</th><th class="num-cell">Об’єкти</th><th class="num-cell">Δ</th><th class="num-cell">Судна</th><th class="num-cell">Δ</th><th class="num-cell">Постр.</th>', fa, function (a) {
            return '<tr><td><strong>' + esc(fmtUaDate(a.attack_date)) + '</strong></td><td class="num-cell">' + fmtNum(a.objects_damaged) + '</td><td class="num-cell">' + fmtDelta(a.delta_objects) + '</td><td class="num-cell">' + fmtNum(a.vessels_damaged) + '</td><td class="num-cell">' + fmtDelta(a.delta_vessels) + '</td><td class="num-cell">' + fmtNum(a.casualties) + '</td></tr>';
          }, 'Немає даних', 'Порожньо.');
          setText('modal-footer-left', 'Зрізів: ' + fa.length);
        } else if (state.modalFilter === 'incidents') {
          var iDate = populatePeriodSelect(getUniqueSortedValues(state.ampuIncidents, function (x) { return x.report_date; }), 'Усі дати');
          var fi = state.ampuIncidents.filter(function (x) { return (!iDate || iDate === '__all__' || x.report_date === iDate) && matchesQ([x.port_or_area, x.description, x.report_date], q); });
          renderVirtualizedTable(body, '<th>Дата</th><th>Порт / Район</th><th>Рівень</th><th>Опис</th><th>Реакція</th>', fi, function (x) {
            return '<tr><td style="white-space:nowrap">' + esc(fmtUaDate(x.report_date)) + '</td><td><strong>' + esc(x.port_or_area) + '</strong></td><td><span class="badge ' + (x.severity === 'high' ? 'badge-error' : 'badge-amber') + '">' + esc(x.severity) + '</span></td><td>' + esc(x.description) + '</td><td>' + esc(x.resolution || '—') + '</td></tr>';
          }, 'Інцидентів немає', 'Оберіть іншу дату.');
          setText('modal-footer-left', 'Інцидентів: ' + fi.length);
        } else {
          populatePeriodSelect([], null);
          var fisps = state.portFacilities.filter(function (f) { return f.status === 'inactive' && matchesQ([f.name, f.port, f.id], q); });
          renderVirtualizedTable(body, '<th>ID</th><th>Портовий засіб</th><th>Порт</th><th>План PFSP</th>', fisps, function (f) {
            return '<tr><td>' + esc(f.id) + '</td><td><strong>' + esc(f.name) + '</strong></td><td>' + esc(f.port) + '</td><td><span class="badge badge-error">' + esc(f.planLabel) + '</span></td></tr>';
          }, 'Немає неактивних ПЗ', 'Усі активні.');
          setText('modal-footer-left', 'ПЗ: ' + fisps.length);
        }
      }
      setText('modal-footer-right', 'Дата звернення: ' + state.lastSyncStamp);
    }

    function openSyncDiagnosticsModal() {
      state.modalMode = 'detail';
      showModalShell('Діагностика джерел та транспорту', 'Режим: ' + state.syncMode + ' · Формат: ' + state.transportMode + (state.merkleRoot ? (' · Merkle: ' + state.merkleRoot.slice(0, 12)) : ''), false, false);
      var rows = state.syncDiagnostics.concat((state.opsSync && state.opsSync.sources) || []);
      renderVirtualizedTable($('modal-body'), '<th>Джерело / Таблиця</th><th>Статус</th><th class="num-cell">Рядків</th><th>Деталі</th>', rows, function (d) {
        return '<tr><td><strong>' + esc(d.table) + '</strong></td><td><span class="badge ' + (d.ok ? 'badge-sage' : 'badge-error') + '">' + (d.ok ? 'OK' : 'Помилка') + '</span></td><td class="num-cell">' + d.rows + '</td><td>' + esc(d.note) + '</td></tr>';
      }, 'Немає запитів', 'Натисніть Оновити.');
      setText('modal-footer-left', 'Джерел: ' + rows.length);
    }

    function openBlockDiagnosticsModal(key) {
      var cfg = BLOCK_TABLES[key]; if (!cfg) return;
      state.modalMode = 'detail';
      showModalShell('SQL: ' + cfg.title, cfg.tables.join(', '), false, false);
      var all = state.syncDiagnostics.concat((state.opsSync && state.opsSync.sources) || []);
      var rows = all.filter(function (d) { return cfg.tables.indexOf(d.table) !== -1 || cfg.tables.some(function (t) { return String(d.table || '').indexOf(t) !== -1; }); });
      renderVirtualizedTable($('modal-body'), '<th>Таблиця</th><th>Статус</th><th class="num-cell">Рядків</th><th>Примітка</th>', rows, function (d) {
        return '<tr><td><strong>' + esc(d.table) + '</strong></td><td><span class="badge ' + (d.ok ? 'badge-sage' : 'badge-error') + '">' + (d.ok ? 'OK' : 'Помилка') + '</span></td><td class="num-cell">' + d.rows + '</td><td>' + esc(d.note) + '</td></tr>';
      }, 'Немає даних', 'Перевірте синхронізацію.');
      setText('modal-footer-left', 'Таблиць: ' + rows.length);
    }

    // ---------- 7. Завантаження (Patch -> MessagePack -> JSON + Live Supabase + VDM) ----------
    async function fetchOptimizedSnapshot() {
      if (window.location && window.location.protocol === 'file:') return false;
      try {
        var cached = await IdbStore.get('snapshot');
        if (cached && cached.rootHash && cached.data) {
          try {
            var pResp = await fetch('./dashboard-patch.json', { cache: 'no-store' });
            if (pResp.ok) {
              var patch = await pResp.json();
              if (patch && patch.baseHash === cached.rootHash && Array.isArray(patch.ops)) {
                var patched = patch.ops.length
                  ? await WorkerEngine.run('applyPatch', { base: cached.data, ops: patch.ops })
                  : cached.data;
                state.transportMode = 'rfc6902-patch (' + patch.ops.length + ' ops)';
                applyDataset(patched);
                await IdbStore.set('snapshot', { data: patched, rootHash: patch.targetHash || state.merkleRoot });
                return true;
              }
            }
          } catch (e) {}
        }

        try {
          var mResp = await fetch('./dashboard-data.msgpack', { cache: 'no-store' });
          if (mResp.ok) {
            var buf = await mResp.arrayBuffer();
            var decoded = await WorkerEngine.run('decodeMsgPack', buf, [buf]);
            if (decoded && typeof decoded === 'object') {
              state.transportMode = 'msgpack';
              applyDataset(decoded);
              await IdbStore.set('snapshot', { data: decoded, rootHash: (decoded._merkle && decoded._merkle.root) || '' });
              return true;
            }
          }
        } catch (e) {}

        var jResp = await fetch('./dashboard-data.json', { cache: 'no-store' });
        if (jResp.ok) {
          var txt = await jResp.text();
          var parsed = await WorkerEngine.run('parseJson', txt);
          state.transportMode = 'json';
          applyDataset(parsed);
          await IdbStore.set('snapshot', { data: parsed, rootHash: (parsed._merkle && parsed._merkle.root) || '' });
          return true;
        }
      } catch (e) {}
      return false;
    }

    async function fetchSupabase(cfg, path, schema) {
      var base = cfg.url.replace(/\/+$/, '');
      var h = { apikey: cfg.anonKey, Accept: 'application/json' };
      if (cfg.anonKey.split('.').length === 3) h.Authorization = 'Bearer ' + cfg.anonKey;
      if (schema && schema !== 'public') h['Accept-Profile'] = schema;
      var resp = await fetch(base + '/rest/v1/' + path, { cache: 'no-store', headers: h });
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      return resp.json();
    }

    async function loadLiveVdm() {
      var vUrl = (ui.vdmUrl || '').trim(), vKey = (ui.vdmKey || '').trim(), vJson = (ui.vdmJsonUrl || '').trim();
      if (!vJson && (!vUrl || !vKey)) return;
      try {
        var raw = null, srcLabel = 'VesselDamageMonitor';
        if (vJson) {
          var r = await fetch(vJson, { cache: 'no-store' });
          if (!r.ok) throw new Error('HTTP ' + r.status);
          raw = await r.json();
        } else {
          var tbls = ui.vdmTable ? [ui.vdmTable.trim()] : ['v_incidents', 'vessel_incidents', 'incidents', 'damaged_vessels'];
          for (var i = 0; i < tbls.length; i++) {
            try {
              raw = await fetchSupabase({ url: vUrl, anonKey: vKey }, tbls[i] + '?select=*&limit=2000', 'public');
              srcLabel = 'VesselDamageMonitor.' + tbls[i];
              break;
            } catch (e) {}
          }
        }
        if (raw && Array.isArray(raw)) {
          // Легка клієнтська нормалізація, якщо підключено безпосередньо до VDM
          var uniq = Object.create(null), k = 0, w = 0, m = 0, sg = 0, rep = 0, cf = 0;
          var incs = raw.map(function (r, idx) {
            var ves = String(r.vessel_name || r.name || r.ship_name || ('Судно #' + (idx + 1))).trim();
            var dt = String(r.incident_date || r.attack_date || r.date || r.event_date || '').slice(0, 10);
            var st = String(r.current_status || r.vessel_status || r.status || 'На плаву');
            var fl = String(r.fleet_type || r.vessel_category || 'ТФ');
            var kk = Number(r.killed || 0), ww = Number(r.wounded || 0), mm = Number(r.missing || 0);
            var key = String(r.imo || ves).toLowerCase();
            var isRep = Boolean(r.is_repeat || uniq[key]); uniq[key] = 1;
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
          state.syncDiagnostics.push({ table: srcLabel, ok: true, rows: incs.length, note: 'Live VDM' });
        } else if (raw && raw.incidents) {
          state.vesselDamageMonitor = raw;
          state.syncDiagnostics.push({ table: srcLabel, ok: true, rows: raw.incidents.length, note: 'Live VDM JSON' });
        }
      } catch (e) {
        state.syncDiagnostics.push({ table: 'VesselDamageMonitor', ok: false, rows: 0, note: e.message });
      }
    }

    async function loadLiveSupabase() {
      var specs = [
        { table: 'sar_metrics', q: 'sar_metrics?select=*&order=id.desc' },
        { table: 'operating_ports', q: 'operating_ports?select=*&order=sort_order.asc' },
        { table: 'channels_status', q: 'channels_status?select=*&order=sort_order.asc' },
        { table: 'seaports', q: 'seaports?select=*&order=sort_order.asc' },
        { table: 'port_facilities', q: 'port_facilities?select=*&order=sort_order.asc' },
        { table: 'sar_units', q: 'sar_units?select=*&order=sort_order.asc' },
        { table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=sort_order.asc' },
        { table: 'vessel_breakdown', q: 'vessel_breakdown?select=*&order=sort_order.asc' },
        { table: 'convention_vessels', q: 'convention_vessels?select=*&order=id.asc' }
      ];
      var res = await Promise.allSettled(specs.map(function (s) { return fetchSupabase(SUPABASE_CONFIG, s.q, 'public'); }));
      var diag = [], okCnt = 0, byT = {};
      specs.forEach(function (sp, i) {
        if (res[i].status === 'fulfilled' && Array.isArray(res[i].value)) {
          byT[sp.table] = res[i].value; okCnt++;
          diag.push({ table: sp.table, ok: true, rows: res[i].value.length, note: 'OK' });
        } else {
          diag.push({ table: sp.table, ok: false, rows: 0, note: (res[i].reason && res[i].reason.message) || 'Error' });
        }
      });

      // Опційно ops_hub в'юхи (не затираємо збережені дані при HTTP 403)
      var extRes = await Promise.allSettled([
        fetchSupabase(SUPABASE_CONFIG, 'v_canal_queues?select=*', 'ops_hub'),
        fetchSupabase(SUPABASE_CONFIG, 'v_ampu_incidents?select=*', 'ops_hub')
      ]);
      if (extRes[0].status === 'fulfilled' && Array.isArray(extRes[0].value) && extRes[0].value.length) state.canalQueues = extRes[0].value;
      diag.push({ table: 'ops_hub.v_canal_queues', ok: extRes[0].status === 'fulfilled', rows: extRes[0].status === 'fulfilled' ? extRes[0].value.length : 0, note: extRes[0].status === 'fulfilled' ? 'OK' : extRes[0].reason.message });
      if (extRes[1].status === 'fulfilled' && Array.isArray(extRes[1].value) && extRes[1].value.length) state.ampuIncidents = extRes[1].value;
      diag.push({ table: 'ops_hub.v_ampu_incidents', ok: extRes[1].status === 'fulfilled', rows: extRes[1].status === 'fulfilled' ? extRes[1].value.length : 0, note: extRes[1].status === 'fulfilled' ? 'OK' : extRes[1].reason.message });

      state.syncDiagnostics = diag;
      if (okCnt === 0) { state.syncMode = 'offline-fallback'; return false; }

      var p = {};
      if (byT.sar_metrics && byT.sar_metrics[0]) {
        var m = byT.sar_metrics[0];
        p.reference_date = m.reference_date; p.ministry = m.ministry; p.department = m.department;
        p.sar = {
          distress24h: +m.distress_24h || 0, distressYtd: +m.distress_ytd || 0,
          ops24h: +m.ops_24h || 0, opsYtd: +m.ops_ytd || 0,
          rescued24h: +m.rescued_24h || 0, rescuedYtd: +m.rescued_ytd || 0,
          escort24h: +m.escort_24h || 0, escortYtd: +m.escort_ytd || 0,
          safety24h: +m.safety_24h || 0, safetyYtd: +m.safety_ytd || 0,
          unitsOnDuty: +m.units_on_duty || 0, unitsTotal: +m.units_total || 1
        };
      }
      if (byT.operating_ports && byT.operating_ports.length) p.operatingPorts = byT.operating_ports.map(function (x) { return { id: x.id, name: x.name, locode: x.locode, statusType: x.status_type, statusLabel: x.status_label, format: x.format_work, berthsActive: x.berths_active, draftMax: x.draft_max, note: x.note }; });
      if (byT.channels_status && byT.channels_status.length) p.channels = byT.channels_status.map(function (x) { return { id: x.id, name: x.name, shortDesc: x.short_desc, statusType: x.status_type, statusLabel: x.status_label, maxDraft: x.max_draft, mode: x.mode, details: x.details }; });
      if (byT.seaports && byT.seaports.length) p.allPortsRegistry = byT.seaports.map(function (x) { return { name: x.name, locode: x.locode, basin: x.basin, status: x.status, statusLabel: x.status_label, facilities: +x.facilities_count || 0, note: x.note }; });
      if (byT.port_facilities && byT.port_facilities.length) p.portFacilities = byT.port_facilities.map(function (x) { return { id: x.id, name: x.name, port: x.port_name, status: x.status, statusLabel: x.status_label, secLevel: x.security_level, actCode: x.act_code, actValid: Boolean(x.act_valid), planStatus: x.plan_status, planLabel: x.plan_label }; });
      if (byT.sar_units && byT.sar_units.length) p.sarUnits = byT.sar_units.map(function (x) { return { unit: x.unit_name, base: x.base_name, status: x.status, readiness: x.readiness }; });
      if (byT.sar_kpi_events) {
        var km = {};
        Object.keys(state.sarKpiDetails || {}).forEach(function (k) { km[k] = { title: state.sarKpiDetails[k].title, events: [] }; });
        byT.sar_kpi_events.forEach(function (ev) {
          var k = ev.kpi_key;
          if (!km[k]) km[k] = { title: ev.kpi_title || k, events: [] };
          km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });
        });
        p.sarKpiDetails = km;
      }
      if (byT.convention_vessels && byT.convention_vessels.length) {
        var act = dedupeBy(byT.convention_vessels.filter(function (r) { return r.is_active !== false; }), function (r) { return r.name || r.id; });
        if (act.length) {
          var isscC = act.filter(function (r) { return String(r.cert_expiry || '').trim() && !/(недійсн|анульов|призупин|відмов)/i.test(String(r.conclusion || '')); }).length;
          p.vesselsSummary = { total: act.length, isscIssued: isscC };
        }
      }
      applyDataset(p);
      state.syncMode = okCnt >= 8 ? 'supabase-ok' : 'supabase-partial';
      await loadLiveVdm();
      return true;
    }

    function updateSyncStatusUI() {
      var btn = $('ops-sync-label');
      if (!btn) return;
      btn.classList.remove('warn', 'err');
      if (state.syncMode === 'supabase-ok') btn.textContent = 'Supabase · ОК';
      else if (state.syncMode === 'supabase-partial') { btn.classList.add('warn'); btn.textContent = 'Supabase · частково'; }
      else { btn.classList.add('err'); btn.textContent = 'Локальний кеш'; }
    }

    function updateClock(syncEv) {
      var now = new Date(), d = formatDateNow(now), t = formatTimeNow(now);
      setText('header-date', d); setText('header-time', t);
      if (syncEv || !state.lastSyncStamp) state.lastSyncStamp = d + ' · ' + t;
    }

    function updateAutoRefreshUI() {
      var b = $('autorefresh-toggle'); if (b) b.setAttribute('aria-pressed', state.autoRefresh ? 'true' : 'false');
      setText('autorefresh-state-text', state.autoRefresh ? 'УВІМК' : 'ВИМК');
      setText('autorefresh-countdown', state.autoRefresh ? '(' + state.countdown + ' с)' : '(пауза)');
    }
    function toggleAutoRefresh() { state.autoRefresh = !state.autoRefresh; if (state.autoRefresh) state.countdown = AUTO_REFRESH_PERIOD; updateAutoRefreshUI(); }
    async function manualRefresh() {
      var ic = $('refresh-icon'); if (ic) { ic.classList.remove('spinning'); void ic.getBoundingClientRect(); ic.classList.add('spinning'); }
      state.countdown = AUTO_REFRESH_PERIOD; updateAutoRefreshUI();
      await fetchOptimizedSnapshot();
      await loadLiveSupabase();
      updateClock(true);
      renderAll(true);
    }

    function toggleAmpu(force) {
      var panel = $('ampu-heading').closest('article');
      var open = panel.classList.toggle('ampu-open', force);
      var btn = $('ampu-toggle');
      btn.textContent = open ? 'Згорнути' : 'Показати порти й канали';
      btn.setAttribute('aria-expanded', open);
    }

    var darkMq = window.matchMedia('(prefers-color-scheme: dark)');
    function applyUI() {
      var root = document.documentElement;
      var dark = ui.mode === 'dark' || (ui.mode === 'auto' && darkMq.matches);
      root.dataset.mode = dark ? 'dark' : 'light';
      ['tone', 'swap', 'modal', 'strip', 'trends', 'flat', 'sql', 'blkCargo', 'blkCalls', 'blkDamage', 'blkMprs', 'blkPorts', 'blkFac', 'blkDocs', 'blkVessels', 'blkAmpu']
        .forEach(function (k) { root.dataset[k] = ui[k]; });
      root.style.setProperty('--primary', ui.accent);
      root.style.setProperty('--us', ui.scale);
      if (AUTO_REFRESH_PERIOD !== +ui.period) { AUTO_REFRESH_PERIOD = +ui.period; state.countdown = AUTO_REFRESH_PERIOD; updateAutoRefreshUI(); }
      document.querySelectorAll('[data-k]').forEach(function (el) {
        if (el.type === 'checkbox') el.checked = ui[el.dataset.k] !== '0';
        else el.value = ui[el.dataset.k] || '';
      });
      document.querySelectorAll('[data-accent]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.accent === ui.accent); });
      fitScreen();
    }
    function saveUI() { try { localStorage.setItem(UI_KEY, JSON.stringify(ui)); } catch (e) {} applyUI(); }
    function openSettings() { $('settings-dialog').showModal(); }

    function fitScreen() {
      var root = document.documentElement, fit = 1;
      root.style.setProperty('--fit', fit);
      if (window.innerWidth <= 1024) return;
      function over() {
        return Array.prototype.some.call(document.querySelectorAll('.dashboard-shell,.topbar,.panel,.sec-panel,.ops-ext-panel,.kpi-tile,.sec-stat-btn,.ext-tile'), function (el) {
          return el.offsetParent && (el.scrollHeight > el.clientHeight + 2);
        });
      }
      while (fit > .74 && over()) { fit -= .03; root.style.setProperty('--fit', fit.toFixed(2)); }
    }

    async function init() {
      try { applyDataset(JSON.parse($('fallback-dashboard-data').textContent)); } catch (e) {}
      var hist = await IdbStore.get('metricHistory');
      if (hist && typeof hist === 'object') state.metricHistory = hist;

      applyUI();
      await fetchOptimizedSnapshot();
      await loadLiveSupabase();
      updateClock(true);
      renderAll(true);
      updateAutoRefreshUI();

      $('operating-ports-list').addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-action="op-port"]'); if (b) openOperatingPortDetail(b.getAttribute('data-id'));
      });
      $('channels-list').addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-action="channel"]'); if (b) openChannelDetail(b.getAttribute('data-id'));
      });
      $('modal-tabs').addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-filter]');
        if (b) { state.modalFilter = b.getAttribute('data-filter'); state.modalPeriod = '__latest__'; renderActiveModalBody(); }
      });
      document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape') {
          if ($('modal-backdrop').classList.contains('open')) closeModal();
          else toggleAmpu(false);
        }
      });

      var dlg = $('settings-dialog');
      dlg.addEventListener('input', function (ev) {
        var k = ev.target.dataset.k; if (!k) return;
        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;
        saveUI();
      });
      dlg.addEventListener('click', function (ev) {
        if (ev.target.dataset.accent) { ui.accent = ev.target.dataset.accent; saveUI(); }
        if (ev.target.id === 'set-reset') { ui = Object.assign({}, UI_DEF); saveUI(); }
        if (ev.target === dlg) dlg.close();
      });
      darkMq.addEventListener('change', applyUI);
      window.addEventListener('resize', fitScreen);

      setInterval(function () {
        updateClock(false);
        if (state.autoRefresh) {
          state.countdown -= 1;
          if (state.countdown <= 0) {
            state.countdown = AUTO_REFRESH_PERIOD;
            loadLiveSupabase().then(function () { updateClock(true); renderAll(true); });
          }
          updateAutoRefreshUI();
        }
      }, 1000);
    }

    window.openSettings = openSettings;
    window.toggleAmpu = toggleAmpu;
    window.toggleAutoRefresh = toggleAutoRefresh;
    window.manualRefresh = manualRefresh;
    window.openSyncDiagnosticsModal = openSyncDiagnosticsModal;
    window.openBlockDiagnosticsModal = openBlockDiagnosticsModal;
    window.openPortsModal = openPortsModal;
    window.openFacilitiesModal = openFacilitiesModal;
    window.openSecurityDocsModal = openSecurityDocsModal;
    window.openSarKpiModal = openSarKpiModal;
    window.openSarDetailsModal = openSarDetailsModal;
    window.openVesselsModal = openVesselsModal;
    window.openCargoStatsModal = openCargoStatsModal;
    window.openVesselCallsModal = openVesselCallsModal;
    window.openDamageRegistryModal = openDamageRegistryModal;
    window.closeModal = closeModal;
    window.handleBackdropClick = handleBackdropClick;
    window.onModalSearch = onModalSearch;
    window.onModalPeriodChange = onModalPeriodChange;

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  })();
  </script>
</body>
</html>
"""

OPS_HUB_SQL = """-- Виконайте у SQL Editor вашого головного проєкту Supabase (bwbbchtyrjuapmgffwnb),
-- щоб усунути HTTP 403 для ops_hub.v_ampu_incidents та відкрити схему ops_hub.
GRANT USAGE ON SCHEMA ops_hub TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_canal_queues TO anon, authenticated, service_role;
GRANT SELECT ON ops_hub.v_ampu_incidents TO anon, authenticated, service_role;

-- Якщо v_ampu_incidents має security_invoker = true і впирається в RLS базової таблиці:
ALTER VIEW ops_hub.v_ampu_incidents SET (security_invoker = false);
ALTER VIEW ops_hub.v_canal_queues SET (security_invoker = false);
"""

DEPLOY_YML = """name: Sync Supabase & Deploy Dashboard

on:
  schedule:
    - cron: '*/30 * * * *'
  workflow_dispatch:
  push:
    branches: [ main ]

permissions:
  contents: write
  pages: write
  id-token: write

jobs:
  sync-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Sync data (JSON + MessagePack + RFC6902 Patch)
        env:
          SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
          SUPABASE_ANON_KEY: ${{ secrets.SUPABASE_ANON_KEY }}
          SUPABASE_SERVICE_ROLE_KEY: ${{ secrets.SUPABASE_SERVICE_ROLE_KEY }}
          DATAPORT_SUPABASE_URL: ${{ secrets.DATAPORT_SUPABASE_URL }}
          DATAPORT_SUPABASE_ANON_KEY: ${{ secrets.DATAPORT_SUPABASE_ANON_KEY }}
          DATAPORT_SUPABASE_SERVICE_ROLE_KEY: ${{ secrets.DATAPORT_SUPABASE_SERVICE_ROLE_KEY }}
          VDM_SUPABASE_URL: ${{ secrets.VDM_SUPABASE_URL }}
          VDM_SUPABASE_ANON_KEY: ${{ secrets.VDM_SUPABASE_ANON_KEY }}
          VDM_SUPABASE_TABLE: ${{ secrets.VDM_SUPABASE_TABLE }}
          VDM_JSON_URL: ${{ secrets.VDM_JSON_URL }}
        run: python scripts/sync_script.py

      - name: Commit updated snapshots if changed
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add dashboard-data.json dashboard-data.msgpack dashboard-patch.json
          git diff --staged --quiet || (git commit -m "chore: sync dashboard data" && git push)

      - name: Upload GitHub Pages artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: '.'

      - name: Deploy to GitHub Pages
        uses: actions/deploy-pages@v4
"""


def extract_fallback_json(root: Path) -> str:
    idx = root / "index.html"
    if idx.exists():
        raw = idx.read_text(encoding="utf-8")
        m = re.search(
            r'<script\s+id="fallback-dashboard-data"\s+type="application/json">(.*?)</script>',
            raw,
            flags=re.DOTALL,
        )
        if m:
            return m.group(1).strip()

    data_file = root / "dashboard-data.json"
    if data_file.exists():
        data = json.loads(data_file.read_text(encoding="utf-8"))
        # Компактний fallback без масивної історії
        slim = {
            k: data.get(k)
            for k in (
                "ministry", "department", "sar", "vesselsSummary",
                "operatingPorts", "channels", "allPortsRegistry",
                "sarUnits", "sarKpiDetails", "vesselBreakdown",
            )
            if k in data
        }
        return json.dumps(slim, ensure_ascii=False, separators=(",", ":"))

    return "{}"


def main() -> None:
    root = Path(__file__).resolve().parent
    idx = root / "index.html"
    if idx.exists() and not (root / "index.html.bak").exists():
        (root / "index.html.bak").write_text(idx.read_text(encoding="utf-8"), encoding="utf-8")

    fallback_json = extract_fallback_json(root)
    html = INDEX_HTML_TEMPLATE.replace("__FALLBACK_JSON__", fallback_json)
    idx.write_text(html, encoding="utf-8")
    print(f"OK: зібрано {idx}")

    sql_dir = root / "sql"
    sql_dir.mkdir(exist_ok=True)
    sql_file = sql_dir / "ops_hub_permissions.sql"
    sql_file.write_text(OPS_HUB_SQL, encoding="utf-8")
    print(f"OK: створено {sql_file}")

    wf_dir = root / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    wf_file = wf_dir / "deploy.yml"
    wf_file.write_text(DEPLOY_YML, encoding="utf-8")
    print(f"OK: оновлено {wf_file}")


if __name__ == "__main__":
    main()