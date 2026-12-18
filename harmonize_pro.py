# harmonize_pro.py
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MAIN_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
MAIN_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"


def probe_mprs_sources() -> None:
    print("=== 1. Перевірка джерел МПРС у Supabase ===")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip() or MAIN_KEY
    for schema, tbl in (
        ("ops_hub", "v_mprs_indicators"),
        ("ops_hub", "v_operational_reports"),
        ("public", "sar_metrics"),
        ("public", "sar_kpi_events"),
    ):
        h = {"apikey": key, "Accept": "application/json"}
        if key.count(".") == 2:
            h["Authorization"] = f"Bearer {key}"
        if schema != "public":
            h["Accept-Profile"] = schema
        try:
            with urlopen(Request(f"{MAIN_URL}/rest/v1/{tbl}?select=*&limit=3", headers=h), timeout=15) as r:
                rows = json.loads(r.read().decode("utf-8"))
            print(f"   [OK] {schema}.{tbl} -> рядків у зразку: {len(rows)}")
        except HTTPError as e:
            msg = e.read().decode("utf-8", errors="replace")[:160]
            print(f"   [ERR {e.code}] {schema}.{tbl} -> {msg}")


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="uk" data-mode="light" data-sql="0">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="artifact-type" content="dashboard">
  <meta name="design-style" content="executive-bridge">
  <title>Оперативний центр ДМВВТ — МІВТ України</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
:root{
  --us:1;--fit:1;--r:.48rem;
  --bg:#e7edf3;--card:#ffffff;--soft:#f4f7fa;--ink:#0d1f33;--mut:#4f6478;--line:#cfd9e4;
  --primary:#1e4d78;--ok:#126b47;--warning:#945206;--error:#b12734;
  --head:color-mix(in srgb,var(--primary) 64%,#071320);
  --tint:color-mix(in srgb,var(--primary) 9%,var(--card));
  color-scheme:light;
}
:root[data-tone=warm]{--bg:#efece6;--soft:#f7f5f0;--line:#dad3c8}
:root[data-tone=neutral]{--bg:#eceeef;--soft:#f6f7f8;--line:#d5d8dc}
:root[data-mode=dark]{
  --bg:#0b131c;--card:#131f2b;--soft:#192837;--ink:#ebf1f7;--mut:#9cb0c4;--line:#293b4e;
  --ok:#52c897;--warning:#ebb254;--error:#f38087;--head:#08121d;
  color-scheme:dark;
}
*{box-sizing:border-box;min-width:0}
html{font-size:calc(clamp(10.5px,min(.82vw,1.62vh),20.5px)*var(--us)*var(--fit))}
body{margin:0;background:var(--bg);color:var(--ink);font:400 .93rem/1.26 'IBM Plex Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer;text-align:left}
:focus-visible{outline:2px solid var(--primary);outline-offset:1px}
svg.i{width:1em;height:1em;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
h1,h2,h3,p{margin:0}

.dashboard-shell{height:100dvh;display:flex;flex-direction:column;gap:.45rem;padding:0 .85rem .5rem;overflow:hidden}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:.6rem;background:var(--head);color:#fff;margin:0 -.85rem;padding:.44rem .85rem;flex-shrink:0}
.topbar-left{display:flex;align-items:center;gap:.6rem;min-width:0}
.ministry-emblem{display:grid;place-items:center;width:2.35rem;height:2.35rem;border-radius:var(--r);background:rgba(255,255,255,.14);color:#fff;flex-shrink:0}
.topbar-title{font-size:1.28rem;font-weight:700;line-height:1.12}
.topbar-org{font-size:.78rem;color:#c3d5e8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.topbar-controls{display:flex;align-items:center;gap:.38rem;flex-shrink:0}
.clock-well{display:flex;align-items:baseline;gap:.36rem;padding:0 .35rem;font-size:.84rem}
.clock-date{color:#c3d5e8}.clock-time{font-size:1.08rem;font-weight:600}

.btn-control,.sync-status-btn,.link-btn,.diag-chip-btn,.tab-btn{
  display:inline-flex;align-items:center;gap:.3rem;border:1px solid var(--line);border-radius:var(--r);
  background:var(--card);padding:.3rem .58rem;font-size:.8rem;font-weight:500;white-space:nowrap
}
.topbar .btn-control,.topbar .sync-status-btn{background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.25);color:#fff}
.topbar .btn-primary-action{background:#fff;border-color:#fff;color:#071320;font-weight:600}
.link-btn,.diag-chip-btn{padding:.14rem .48rem;font-size:.76rem;font-weight:600;color:var(--primary);background:transparent}
button:hover{border-color:var(--primary)}
.sync-status-btn::before,.toggle-dot{content:"";width:.45rem;height:.45rem;border-radius:50%;background:var(--ok)}
.topbar .sync-status-btn::before,.topbar .toggle-dot{background:#5be0a5}
.sync-status-btn.warn::before{background:#ffc966}.sync-status-btn.err::before{background:#ff888f}
[aria-pressed=false] .toggle-dot{background:#90a4b8}
.spinning{animation:spin .5s}@keyframes spin{to{transform:rotate(360deg)}}

/* Стрічка оперативної уваги */
.attention{display:flex;align-items:stretch;gap:.4rem;flex-shrink:0}
.attention b.t{align-self:center;font-size:.82rem;color:var(--mut);white-space:nowrap;margin-right:.1rem}
.att{flex:1;display:flex;align-items:center;gap:.45rem;background:var(--card);border:1px solid var(--line);border-left:.26rem solid var(--c);border-radius:var(--r);padding:.22rem .55rem}
.att strong{font-size:1.25rem;font-weight:700;color:var(--c);line-height:1}
.att span{font-size:.8rem;font-weight:500;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* 3-ярусна 12-колонкова пропорційна сітка */
.bridge-grid{flex:1;min-height:0;display:grid;grid-template-rows:minmax(0,1.22fr) minmax(0,.88fr) minmax(0,.52fr);gap:.45rem}
.band-1{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:.45rem;min-height:0}
.band-2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr) minmax(0,1.1fr);gap:.45rem;min-height:0}
.band-3{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.45rem;min-height:0}

.panel{
  display:flex;flex-direction:column;gap:.28rem;background:var(--card);border:1px solid var(--line);
  border-radius:calc(var(--r)*1.25);padding:.44rem .66rem;min-height:0;box-shadow:0 1px 2px rgba(13,31,51,.05)
}
.panel-header{display:flex;align-items:center;justify-content:space-between;gap:.45rem;flex-shrink:0}
.head-text{display:flex;flex-direction:column;gap:.02rem;min-width:0}
.panel-title{font-size:.98rem;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.desc{font-size:.74rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.panel-actions{display:flex;align-items:center;gap:.3rem;flex-shrink:0}
.fresh-pill{font-size:.72rem;padding:.06rem .4rem;border-radius:var(--r);background:var(--soft);border:1px solid var(--line);color:var(--mut);white-space:nowrap}
.fresh-pill.stale{color:var(--warning);border-color:color-mix(in srgb,var(--warning) 48%,var(--line));background:color-mix(in srgb,var(--warning) 8%,var(--card))}

/* Ярус 1.1: ДП АМПУ */
.ampu-stats-strip{
  display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;justify-content:space-between;
  background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.22rem .5rem;font-size:.78rem;flex-shrink:0
}
.ampu-chips{display:flex;gap:.65rem;flex-wrap:wrap;align-items:center}
.ampu-chip b{font-weight:700;color:var(--ink)}
.ampu-split{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1.05fr;gap:.65rem}
.sub-well{display:flex;flex-direction:column;min-height:0}
.sub-well-header{display:flex;justify-content:space-between;font-size:.73rem;font-weight:600;color:var(--mut);padding-bottom:.16rem;border-bottom:1.5px solid var(--line);flex-shrink:0}
.status-list{flex:1;display:flex;flex-direction:column;justify-content:space-between;min-height:0;overflow:auto}
.list-row-btn{flex:1 0 auto;display:flex;align-items:center;justify-content:space-between;gap:.4rem;width:100%;background:none;border:0;border-bottom:1px solid var(--line);padding:.14rem .18rem}
.list-row-btn:last-child{border-bottom:0}.list-row-btn:hover{background:var(--soft)}
.port-line{display:flex;align-items:baseline;gap:.4rem;min-width:0;flex:1}
.port-name{font-size:.82rem;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.port-meta{font-size:.72rem;color:var(--mut);white-space:nowrap}
.row-main{display:flex;flex-direction:column;min-width:0;flex:1}
.row-name{font-size:.82rem;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row-meta{font-size:.72rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ampu-inc-bar{display:flex;align-items:center;justify-content:space-between;gap:.5rem;border-top:1px solid var(--line);padding-top:.22rem;font-size:.76rem;flex-shrink:0}
.ampu-inc-text{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink)}

/* Ярус 1.2: КП МПРС (3x2) */
.sar-grid{flex:1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:.36rem;min-height:0}
.kpi-tile,.ext-tile{
  display:flex;flex-direction:column;justify-content:space-between;gap:.12rem;
  background:var(--soft);border:1px solid var(--line);border-radius:var(--r);padding:.34rem .52rem;min-height:0;overflow:hidden
}
.kpi-label,.ext-lbl{font-size:.78rem;font-weight:600;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi-figures{display:flex;align-items:baseline;justify-content:space-between;gap:.3rem}
.kpi-hero{font-size:1.95rem;font-weight:700;line-height:1;letter-spacing:-.02em;white-space:nowrap}
.kpi-ytd-val{font-size:.94rem;font-weight:600;color:var(--mut)}
.kpi-sub-row{display:flex;justify-content:space-between;align-items:baseline;font-size:.7rem;color:var(--mut)}

/* Ярус 2: 3 пропорційні аналітичні панелі */
.cargo-2{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:.36rem;min-height:0}
.calls-3{flex:1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.36rem;min-height:0}
.vdm-2x2{flex:1;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:.36rem;min-height:0}
.ext-val{font-size:1.68rem;font-weight:700;line-height:1.05;white-space:nowrap}
.vdm-2x2 .ext-val{font-size:1.42rem}
.ext-sub{font-size:.72rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ratio-bar{display:flex;gap:2px;height:.28rem;flex-shrink:0;border-radius:1rem;overflow:hidden;background:var(--line);width:100%}
.ratio-seg-sage,.readiness-bar-fill{background:var(--ok)}.ratio-seg-cyan{background:var(--primary)}.ratio-seg-amber{background:var(--warning)}.ratio-seg-muted{background:#8b9aa9}
.readiness-bar-track{height:.28rem;border-radius:1rem;overflow:hidden;background:var(--line);width:100%}

/* Ярус 3: 4 рівні картки морської безпеки */
.comp-panel{justify-content:space-between}
.comp-figs{display:flex;align-items:baseline;justify-content:space-between;gap:.45rem;margin:.08rem 0}
.comp-fig{display:inline-flex;align-items:baseline;gap:.24rem}
.comp-fig b{font-size:1.58rem;font-weight:700;line-height:1}
.comp-fig span{font-size:.74rem;color:var(--mut)}

.num-sage,.accent-sage{color:var(--ok)}.num-amber,.accent-amber{color:var(--warning)}.num-error{color:var(--error)}.num-cyan,.accent-cyan{color:var(--primary)}.num-muted{color:var(--mut)}
.badge{--c:var(--mut);display:inline-flex;padding:.08rem .42rem;border-radius:var(--r);font-size:.72rem;font-weight:600;white-space:nowrap;color:var(--c);background:color-mix(in srgb,var(--c) 12%,transparent)}
.badge-sage{--c:var(--ok)}.badge-amber{--c:var(--warning)}.badge-error{--c:var(--error)}.badge-cyan{--c:var(--primary)}
html:not([data-sql="1"]) .diag-chip-btn,html[data-strip="0"] .attention{display:none}

/* Модалки та налаштування */
.modal-backdrop{position:fixed;inset:0;display:none;place-items:center;padding:1rem;background:rgba(6,18,30,.58);z-index:10}
.modal-backdrop.open{display:grid}
.modal-dialog,#settings-dialog{display:flex;flex-direction:column;width:min(76rem,95vw);max-height:89dvh;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:calc(var(--r)*1.4);box-shadow:0 1.5rem 4rem rgba(0,0,0,.32);overflow:hidden}
[data-modal=compact] .modal-dialog{width:min(56rem,94vw)}[data-modal=wide] .modal-dialog{width:96vw;height:92dvh;max-height:92dvh}
.modal-header,.modal-toolbar,.modal-footer,.modal-body{padding:.75rem 1.15rem}
.modal-header,.modal-footer{display:flex;justify-content:space-between;align-items:center;gap:1rem;border-bottom:1px solid var(--line)}
.modal-footer{border:0;border-top:1px solid var(--line);font-size:.8rem;color:var(--mut)}
.modal-title{font-size:1.2rem;font-weight:700}.modal-subtitle{font-size:.84rem;color:var(--mut)}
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

html[data-blk-ampu="0"] [aria-labelledby=ampu-heading],
html[data-blk-mprs="0"] [aria-labelledby=mprs-heading],
html[data-blk-cargo="0"] [aria-labelledby=econ-heading],
html[data-blk-calls="0"] [aria-labelledby=calls-heading],
html[data-blk-damage="0"] [aria-labelledby=ext-damage-heading],
html[data-blk-ports="0"] .band-3{display:none}

@media(max-width:1080px){
  html{font-size:calc(14px*var(--us))}.dashboard-shell{height:auto;overflow:visible}
  .topbar,.topbar-controls,.attention{flex-wrap:wrap}
  .bridge-grid,.band-1,.band-2,.band-3,.ampu-split{grid-template-columns:1fr;grid-template-rows:none}
}
@media(max-width:640px){
  .sar-grid,.cargo-2,.calls-3,.vdm-2x2,.set{grid-template-columns:1fr;grid-template-rows:none}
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
          <h1 class="topbar-title">Оперативний центр ДМВВТ</h1>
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

    <nav class="attention" id="attention" aria-label="Оперативна увага"></nav>

    <main class="bridge-grid">
      <!-- ЯРУС 1: ДП «АМПУ» + КП «МПРС» -->
      <section class="band-1">
        <article class="panel" aria-labelledby="ampu-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="ampu-heading">ДП «АМПУ» — Порти, канали та навігаційна обстановка</h3>
              <p class="desc" id="ampu-bulletin-line">Диспетчерський бюлетень…</p>
            </div>
            <div class="panel-actions">
              <span class="fresh-pill" id="ampu-fresh-pill">АМПУ: —</span>
              <button type="button" class="diag-chip-btn" onclick="openBlockDiagnosticsModal('ampu')">SQL</button>
              <button type="button" class="link-btn" onclick="openVesselCallsModal('canals')">Черги →</button>
            </div>
          </div>

          <div class="ampu-stats-strip">
            <div class="ampu-chips">
              <span class="ampu-chip">Портів: <b id="ampu-working-ports">—</b></span>
              <span class="ampu-chip">Канали: <b id="ampu-open-canals">—</b></span>
              <span class="ampu-chip">Лід: <b id="ampu-ice-state">0</b></span>
              <span class="ampu-chip">Плавзасобів: <b id="ampu-craft-count">—</b></span>
            </div>
            <span class="desc" id="ampu-dispatcher"></span>
          </div>

          <div class="ampu-split">
            <div class="sub-well">
              <div class="sub-well-header"><span id="operating-ports-heading">Діючі порти</span><span>Режим</span></div>
              <div class="status-list" id="operating-ports-list"></div>
            </div>
            <div class="sub-well">
              <div class="sub-well-header"><span id="channels-heading">Канали та Морський коридор</span><span>Статус</span></div>
              <div class="status-list" id="channels-list"></div>
            </div>
          </div>

          <div class="ampu-inc-bar">
            <span class="ampu-inc-text" id="ampu-latest-inc">Події АМПУ: завантаження…</span>
            <button type="button" class="link-btn" onclick="openDamageRegistryModal('incidents')">Журнал (<span id="ampu-inc-total">0</span>) →</button>
          </div>
        </article>

        <article class="panel" aria-labelledby="mprs-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="mprs-heading">КП «МПРС» — Пошуково-рятувальна служба</h3>
              <p class="desc" id="mprs-sub-line">Реагування за звітну добу / з початку року</p>
            </div>
            <div class="panel-actions">
              <span class="fresh-pill" id="mprs-fresh-pill">Звіт: —</span>
              <button type="button" class="diag-chip-btn" onclick="openBlockDiagnosticsModal('mprs')">SQL</button>
              <button type="button" class="link-btn" onclick="openSarDetailsModal()">Флот (<span id="sar-units-ratio-hdr">0/0</span>) →</button>
            </div>
          </div>

          <div class="sar-grid">
            <button type="button" class="kpi-tile" onclick="openSarKpiModal('distress')">
              <div class="kpi-label">Сигнали лиха</div>
              <div class="kpi-figures"><span class="kpi-hero accent-cyan" id="sar-distress-24h">0</span><span class="kpi-ytd-val" id="sar-distress-ytd">0</span></div>
              <div class="kpi-sub-row"><span>за добу</span><span>з поч. року</span></div>
            </button>

            <button type="button" class="kpi-tile" onclick="openSarKpiModal('operations')">
              <div class="kpi-label">Операції SAR</div>
              <div class="kpi-figures"><span class="kpi-hero accent-cyan" id="sar-ops-24h">0</span><span class="kpi-ytd-val" id="sar-ops-ytd">0</span></div>
              <div class="kpi-sub-row"><span>за добу</span><span>з поч. року</span></div>
            </button>

            <button type="button" class="kpi-tile" onclick="openSarKpiModal('rescued')">
              <div class="kpi-label">Врятовано осіб</div>
              <div class="kpi-figures"><span class="kpi-hero accent-sage" id="sar-rescued-24h">0</span><span class="kpi-ytd-val" id="sar-rescued-ytd">0</span></div>
              <div class="kpi-sub-row"><span>за добу</span><span>з поч. року</span></div>
            </button>

            <button type="button" class="kpi-tile" onclick="openSarKpiModal('escort')">
              <div class="kpi-label">Супровід суден</div>
              <div class="kpi-figures"><span class="kpi-hero" id="sar-escort-24h">0</span><span class="kpi-ytd-val" id="sar-escort-ytd">0</span></div>
              <div class="kpi-sub-row"><span>за добу</span><span>з поч. року</span></div>
            </button>

            <button type="button" class="kpi-tile" onclick="openSarKpiModal('safety')">
              <div class="kpi-label">Повідомл. Safety</div>
              <div class="kpi-figures"><span class="kpi-hero accent-amber" id="sar-safety-24h">0</span><span class="kpi-ytd-val" id="sar-safety-ytd">0</span></div>
              <div class="kpi-sub-row"><span>за добу</span><span>з поч. року</span></div>
            </button>

            <button type="button" class="kpi-tile" onclick="openSarDetailsModal()">
              <div class="kpi-label">Готовність сил</div>
              <div class="kpi-figures"><span class="kpi-hero accent-sage" id="sar-units-ratio">0 / 0</span><span class="kpi-ytd-val" id="sar-units-pct">0%</span></div>
              <div class="readiness-bar-track"><div class="readiness-bar-fill" id="sar-units-bar" style="width:0%"></div></div>
            </button>
          </div>
        </article>
      </section>

      <!-- ЯРУС 2: ЕКОНОМІЧНИЙ ПУЛЬС (DATAPORT) ТА ВОЄННІ ВТРАТИ (VDM + DATAPORT) -->
      <section class="band-2">
        <article class="panel" aria-labelledby="econ-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="econ-heading">Перевалка вантажів</h3>
              <p class="desc" id="ext-cargo-period">DataPort · завантаження…</p>
            </div>
            <div class="panel-actions">
              <span class="fresh-pill" id="dp-fresh-pill">Зріз: —</span>
              <button type="button" class="link-btn" onclick="openCargoStatsModal('all')">Порти →</button>
            </div>
          </div>

          <div class="cargo-2">
            <button type="button" class="ext-tile" onclick="openCargoStatsModal('great_odessa')">
              <span class="ext-lbl">Велика Одеса</span>
              <span class="ext-val num-cyan" id="ext-cargo-odessa">0</span>
              <span class="ext-sub" id="ext-cargo-odessa-sub">тис. т</span>
            </button>
            <button type="button" class="ext-tile" onclick="openCargoStatsModal('danube')">
              <span class="ext-lbl">Дунайський кластер</span>
              <span class="ext-val num-sage" id="ext-cargo-danube">0</span>
              <span class="ext-sub" id="ext-cargo-danube-sub">тис. т</span>
            </button>
          </div>

          <div class="ratio-bar" id="ext-cargo-bar"><div class="ratio-seg-cyan" style="width:0%"></div><div class="ratio-seg-sage" style="width:0%"></div></div>
        </article>

        <article class="panel" aria-labelledby="calls-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="calls-heading">Суднозаходи та пропускна здатність</h3>
              <p class="desc" id="ext-calls-sub">Порти · Коридор · Канал Суліна</p>
            </div>
            <div class="panel-actions">
              <button type="button" class="link-btn" onclick="openVesselCallsModal('ports')">Детальніше →</button>
            </div>
          </div>

          <div class="calls-3">
            <button type="button" class="ext-tile" onclick="openVesselCallsModal('ports')">
              <span class="ext-lbl">Порти (всього)</span>
              <span class="ext-val" id="ext-calls-ports">0</span>
              <span class="ext-sub" id="ext-calls-ports-sub">—</span>
            </button>
            <button type="button" class="ext-tile" onclick="openVesselCallsModal('corridor')">
              <span class="ext-lbl">Коридор В.О.</span>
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

        <article class="panel" aria-labelledby="ext-damage-heading">
          <div class="panel-header">
            <div class="head-text">
              <h3 class="panel-title" id="ext-damage-heading">Воєнні втрати: об’єкти та флот</h3>
              <p class="desc" id="ext-damage-sub">VesselDamageMonitor · DataPort</p>
            </div>
            <div class="panel-actions">
              <span class="fresh-pill" id="vdm-fresh-pill">VDM: —</span>
              <button type="button" class="link-btn" onclick="openDamageRegistryModal('vdm')">Реєстр VDM →</button>
            </div>
          </div>

          <div class="vdm-2x2">
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('attacks')">
              <span class="ext-lbl">Об’єкти (DataPort)</span>
              <span class="ext-val num-error" id="ext-dmg-objects">0</span>
              <span class="ext-sub" id="ext-dmg-objects-sub">Δ 0</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('vdm')">
              <span class="ext-lbl">Судна (VDM)</span>
              <span class="ext-val num-amber" id="ext-dmg-vessels">0</span>
              <span class="ext-sub" id="ext-dmg-vessels-sub">унік. 0 · повт. 0</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('vdm')">
              <span class="ext-lbl">Затонулі / ТФ</span>
              <span class="ext-val" id="ext-dmg-sunk">0</span>
              <span class="ext-sub" id="ext-dmg-sunk-sub">ТФ: 0 · в рейсі: 0</span>
            </button>
            <button type="button" class="ext-tile" onclick="openDamageRegistryModal('vdm')">
              <span class="ext-lbl">Постраждалі</span>
              <span class="ext-val num-error" id="ext-dmg-casualties">0</span>
              <span class="ext-sub" id="ext-dmg-casualties-sub">заг. 0 · пор. 0 · зн. 0</span>
            </button>
          </div>
        </article>
      </section>

      <!-- ЯРУС 3: МОРСЬКА БЕЗПЕКА (4 РІВНІ КАРТКИ В ОДИН РЯД) -->
      <section class="band-3" aria-label="Морська безпека та реєстри">
        <button type="button" class="panel comp-panel" onclick="openPortsModal('all')">
          <div class="panel-header"><h3 class="panel-title">Морські порти (<span id="sec-ports-total">0</span>)</h3><span class="desc">PortSecurity →</span></div>
          <div class="comp-figs">
            <span class="comp-fig"><b class="num-sage" id="sec-ports-open">0</b><span>відкр.</span></span>
            <span class="comp-fig"><b class="num-amber" id="sec-ports-closed">0</b><span>закр.</span></span>
            <span class="comp-fig"><b class="num-muted" id="sec-ports-inactive">0</b><span>неакт.</span></span>
          </div>
          <div class="ratio-bar" id="sec-ports-bar"><div class="ratio-seg-sage"></div><div class="ratio-seg-amber"></div><div class="ratio-seg-muted"></div></div>
        </button>

        <button type="button" class="panel comp-panel" onclick="openFacilitiesModal('all')">
          <div class="panel-header"><h3 class="panel-title">Портові засоби (<span id="sec-fac-total">0</span>)</h3><span class="desc" id="sec-fac-pct-lbl">ISPS →</span></div>
          <div class="comp-figs">
            <span class="comp-fig"><b class="num-sage" id="sec-fac-open">0</b><span>діючих</span></span>
            <span class="comp-fig"><b class="num-muted" id="sec-fac-inactive">0</b><span>призупинено</span></span>
          </div>
          <div class="ratio-bar" id="sec-fac-bar"><div class="ratio-seg-sage"></div><div class="ratio-seg-muted"></div></div>
        </button>

        <button type="button" class="panel comp-panel" onclick="openSecurityDocsModal('all')">
          <div class="panel-header"><h3 class="panel-title">Документи охорони</h3><span class="desc">SoCPF / PFSP →</span></div>
          <div class="comp-figs">
            <span class="comp-fig"><b class="num-cyan" id="sec-acts-count">0</b><span>актів</span></span>
            <span class="comp-fig"><b class="num-sage" id="sec-plans-active">0</b><span>діючих</span></span>
            <span class="comp-fig"><b class="num-error" id="sec-plans-inactive">0</b><span>недіючих</span></span>
          </div>
          <div class="ratio-bar" id="sec-docs-bar"><div class="ratio-seg-sage"></div><div class="ratio-seg-amber"></div></div>
        </button>

        <button type="button" class="panel comp-panel" onclick="openVesselsModal()">
          <div class="panel-header"><h3 class="panel-title">Судна під прапором UA</h3><span class="desc" id="sec-issc-hint">ISSC →</span></div>
          <div class="comp-figs">
            <span class="comp-fig"><b class="num-cyan" id="sec-vessels-count">0</b><span>конвенц.</span></span>
            <span class="comp-fig"><b class="num-sage" id="sec-issc-count">0</b><span>чинних ISSC</span></span>
          </div>
          <div class="ratio-bar" id="sec-vessels-bar"><div class="ratio-seg-cyan"></div><div class="ratio-seg-amber"></div></div>
        </button>
      </section>
    </main>
  </div>

  <!-- Модальне вікно -->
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

  <!-- Налаштування -->
  <dialog id="settings-dialog" aria-labelledby="set-title">
    <div class="modal-header">
      <h2 class="modal-title" id="set-title">Налаштування дашборду та джерел</h2>
      <button type="button" class="btn-control" onclick="this.closest('dialog').close()">Готово</button>
    </div>
    <div class="modal-body" style="display:grid;gap:.6rem">
      <label class="set"><span>Режим теми</span><select data-k="mode"><option value="light">Світлий</option><option value="dark">Темний</option><option value="auto">Системний</option></select></label>
      <div class="set"><span>Акцент</span><div class="sw"><button type="button" data-accent="#1e4d78" style="background:#1e4d78"></button><button type="button" data-accent="#1d4f9e" style="background:#1d4f9e"></button><button type="button" data-accent="#0f6b66" style="background:#0f6b66"></button><button type="button" data-accent="#3f4f63" style="background:#3f4f63"></button><input type="color" data-k="accent"></div></div>
      <label class="set"><span>Фон</span><select data-k="tone"><option value="cool">Холодний</option><option value="neutral">Нейтральний</option><option value="warm">Теплий</option></select></label>
      <label class="set"><span>Масштаб</span><input type="range" data-k="scale" min="0.9" max="1.2" step="0.05"></label>
      <label class="set"><span>Модальні вікна</span><select data-k="modal"><option value="standard">Стандартні</option><option value="compact">Компактні</option><option value="wide">На весь екран</option></select></label>
      <label class="set"><span>Оперативна увага</span><select data-k="strip"><option value="1">Показувати</option><option value="0">Приховати</option></select></label>
      <label class="set"><span>SQL-кнопки</span><select data-k="sql"><option value="0">Приховати</option><option value="1">Показувати</option></select></label>
      <label class="set"><span>Автооновлення</span><select data-k="period"><option value="30">30 сек</option><option value="60">1 хв</option><option value="300">5 хв</option></select></label>

      <div style="border-top:1px solid var(--line);padding-top:.55rem;display:grid;gap:.45rem">
        <strong style="font-size:.86rem">Підключення VesselDamageMonitor</strong>
        <label class="set"><span>VDM Supabase URL</span><input type="url" class="field-input" data-k="vdmUrl"></label>
        <label class="set"><span>VDM Anon Key</span><input type="text" class="field-input" data-k="vdmKey"></label>
        <label class="set"><span>VDM Таблиця</span><input type="text" class="field-input" data-k="vdmTable"></label>
      </div>

      <div style="border-top:1px solid var(--line);padding-top:.55rem">
        <div style="font-size:.84rem;font-weight:600;margin-bottom:.35rem">Видимість блоків</div>
        <div class="set-blocks">
          <label class="blk-chk"><input type="checkbox" data-k="blkAmpu"><span>ДП «АМПУ»</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkMprs"><span>КП «МПРС»</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkCargo"><span>Перевалка (DataPort)</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkCalls"><span>Суднозаходи та канали</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkDamage"><span>Воєнні втрати (VDM)</span></label>
          <label class="blk-chk"><input type="checkbox" data-k="blkPorts"><span>Морська безпека (ISPS)</span></label>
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

    var UI_KEY = 'miwt_dmvvt_ui_v6';
    var UI_DEF = {
      mode: 'light', accent: '#1e4d78', tone: 'cool', scale: '1',
      modal: 'standard', strip: '1', sql: '0', period: '30',
      vdmUrl: '__VDM_URL__', vdmKey: '__VDM_KEY__', vdmTable: 'vessel_incidents',
      blkAmpu: '1', blkMprs: '1', blkCargo: '1', blkCalls: '1', blkDamage: '1', blkPorts: '1'
    };
    var ui = Object.assign({}, UI_DEF);
    try { Object.assign(ui, JSON.parse(localStorage.getItem(UI_KEY) || '{}')); } catch (e) {}

    var IdbStore = (function () {
      var DB_NAME = 'miwt_ops_cache_v3', STORE = 'kv', dbPromise = null;
      function openDb() {
        if (!('indexedDB' in window)) return Promise.resolve(null);
        if (!dbPromise) {
          dbPromise = new Promise(function (resolve) {
            var req = indexedDB.open(DB_NAME, 1);
            req.onupgradeneeded = function () { if (!req.result.objectStoreNames.contains(STORE)) req.result.createObjectStore(STORE); };
            req.onsuccess = function () { resolve(req.result); };
            req.onerror = function () { resolve(null); };
          });
        }
        return dbPromise;
      }
      return {
        get: function (k) {
          return openDb().then(function (db) {
            if (!db) return null;
            return new Promise(function (res) {
              var rq = db.transaction(STORE, 'readonly').objectStore(STORE).get(k);
              rq.onsuccess = function () { res(rq.result || null); }; rq.onerror = function () { res(null); };
            });
          });
        },
        set: function (k, v) {
          return openDb().then(function (db) {
            if (!db) return;
            return new Promise(function (res) {
              var tx = db.transaction(STORE, 'readwrite'); tx.objectStore(STORE).put(v, k);
              tx.oncomplete = res; tx.onerror = res;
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
        '    const b=u[o++];if(b<=0x7f)return b;if(b>=0xe0)return b-256;',
        '    if((b&0xe0)===0xa0){const l=b&0x1f,s=td.decode(u.subarray(o,o+l));o+=l;return s;}',
        '    if((b&0xf0)===0x90)return arr(b&0x0f);if((b&0xf0)===0x80)return obj(b&0x0f);',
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
        w.onmessage = function (ev) { var p = pend[ev.data.id]; if (!p) return; delete pend[ev.data.id]; if (ev.data.ok) p.resolve(ev.data.result); else p.reject(new Error(ev.data.error)); };
      } catch (e) { w = null; }
      return {
        run: function (type, payload, transfer) {
          if (!w) { if (type === 'parseJson') return Promise.resolve(JSON.parse(payload)); return Promise.reject(new Error('No WebWorker')); }
          var id = ++seq;
          return new Promise(function (resolve, reject) { pend[id] = { resolve: resolve, reject: reject }; w.postMessage({ id: id, type: type, payload: payload }, transfer || []); });
        }
      };
    })();

    var AUTO_REFRESH_PERIOD = 30;
    var KYIV_FMT = new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Kyiv', year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
    });
    function kyivParts(d) { var o = {}; KYIV_FMT.formatToParts(d || new Date()).forEach(function (p) { o[p.type] = p.value; }); return o; }
    function formatDateNow(d) { var p = kyivParts(d); return p.day + '.' + p.month + '.' + p.year; }
    function formatTimeNow(d) { var p = kyivParts(d); return p.hour + ':' + p.minute + ':' + p.second; }

    var BLOCK_TABLES = {
      mprs: { title: 'КП «МПРС»', tables: ['sar_metrics', 'sar_units', 'sar_kpi_events', 'ops_hub.v_mprs_indicators', 'ops_hub.v_operational_reports'] },
      ampu: { title: 'ДП «АМПУ»', tables: ['operating_ports', 'channels_status', 'ops_hub.v_canal_queues', 'ops_hub.v_ampu_incidents'] }
    };
    var OCCUPIED_PORTS = { 'бердянськ':1, 'маріуполь':1, 'миколаїв':1, 'ольвія':1, 'херсон':1, 'скадовськ':1, 'білгород-дністровський':1, 'білгород-дн.':1 };

    var state = {
      autoRefresh: true, countdown: AUTO_REFRESH_PERIOD,
      reportDate: '', lastSyncStamp: '', syncMode: 'init', transportMode: 'fallback',
      syncDiagnostics: [], merkleRoot: '',
      sar: { distress24h: 0, distressYtd: 0, ops24h: 0, opsYtd: 0, rescued24h: 0, rescuedYtd: 0, escort24h: 0, escortYtd: 0, safety24h: 0, safetyYtd: 0, unitsOnDuty: 0, unitsTotal: 1 },
      vesselsSummary: { total: 0, isscIssued: 0 },
      operatingPorts: [], channels: [], allPortsRegistry: [], portFacilities: [],
      sarUnits: [], sarKpiDetails: {}, vesselBreakdown: [], portCargoStats: [],
      vesselCallsByPort: [], corridorStats: [], canalQueues: [], attacksLatest: null,
      attacksRecent: [], ampuIncidents: [], vesselDamageMonitor: null,
      opsMprsIndicators: [], opsOperationalReports: [],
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
      var s = String(iso).trim(), m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
      if (m) return m[3] + '.' + m[2] + '.' + m[1];
      var ym = s.match(/^(\d{4})-(\d{2})$/);
      return ym ? ym[2] + '.' + ym[1] : s;
    }

    function dedupeBy(list, fn) {
      if (!Array.isArray(list)) return [];
      var seen = Object.create(null), out = [];
      for (var i = 0; i < list.length; i++) {
        var it = list[i]; if (!it || typeof it !== 'object') continue;
        var k = String(fn(it) || '').trim().toLowerCase();
        if (!k || seen[k]) continue;
        seen[k] = true; out.push(it);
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
        var p = String(r.period || (r.latest_date ? String(r.latest_date).slice(0, 7) : '') || '');
        (byPer[p] = byPer[p] || []).push(r);
      });
      var out = [];
      Object.keys(byPer).forEach(function (p) {
        var grp = byPer[p], sigs = Object.create(null), seen = Object.create(null);
        grp.forEach(function (r) { if ((Number(r.vessels_count) || 0) > 0) sigs[(Number(r.total_kt) || 0).toFixed(2) + '|' + (Number(r.grain_kt) || 0).toFixed(2)] = true; });
        grp.forEach(function (r) {
          var pn = String(r.port_name || '').trim(), pl = pn.toLowerCase(), vc = Number(r.vessels_count) || 0;
          var sig = (Number(r.total_kt) || 0).toFixed(2) + '|' + (Number(r.grain_kt) || 0).toFixed(2);
          if (vc === 0 && OCCUPIED_PORTS[pl] && sigs[sig]) return;
          if (seen[pl]) return;
          seen[pl] = true;
          out.push(Object.assign({}, r, { period: r.period || p }));
        });
      });
      out.sort(function (a, b) {
        var pa = String(a.period || ''), pb = String(b.period || '');
        return pa !== pb ? pb.localeCompare(pa) : ((Number(b.total_kt) || 0) - (Number(a.total_kt) || 0));
      });
      return out;
    }

    function applyOpsMprsIfNewer() {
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
    }

    function applyDataset(data) {
      if (!data || typeof data !== 'object') return;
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
      if (Array.isArray(data.vesselBreakdown) && data.vesselBreakdown.length) state.vesselBreakdown = dedupeBy(data.vesselBreakdown, function (v) { return (v.category || '') + '|' + (v.flag || ''); });
      if (data.vesselsSummary && Number(data.vesselsSummary.total) > 0) state.vesselsSummary = { total: +data.vesselsSummary.total || 0, isscIssued: +data.vesselsSummary.isscIssued || 0 };
      if (Array.isArray(data.portCargoStats)) state.portCargoStats = data.portCargoStats;
      if (Array.isArray(data.vesselCallsByPort)) state.vesselCallsByPort = data.vesselCallsByPort;
      if (Array.isArray(data.corridorStats) && data.corridorStats.length) state.corridorStats = sanitizeCorridorStats(data.corridorStats);
      if (Array.isArray(data.canalQueues)) state.canalQueues = data.canalQueues;
      if (data.attacksLatest) state.attacksLatest = data.attacksLatest;
      if (Array.isArray(data.attacksRecent)) state.attacksRecent = data.attacksRecent;
      if (Array.isArray(data.ampuIncidents)) state.ampuIncidents = data.ampuIncidents;
      if (data.vesselDamageMonitor) state.vesselDamageMonitor = data.vesselDamageMonitor;
      if (Array.isArray(data.opsMprsIndicators)) state.opsMprsIndicators = data.opsMprsIndicators;
      if (Array.isArray(data.opsOperationalReports)) state.opsOperationalReports = data.opsOperationalReports;
      if (data.opsReportingSync) state.opsSync = data.opsReportingSync;
      if (data.dataportMeta) state.dataportMeta = data.dataportMeta;
      applyOpsMprsIfNewer();
    }

    function parseKyivEventMs(s) {
      var m = String(s == null ? '' : s).trim().match(/^(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\D+(\d{1,2}):(\d{2})/);
      if (!m) return null;
      var now = kyivParts(new Date()), nowMs = Date.UTC(+now.year, +now.month - 1, +now.day, +now.hour, +now.minute);
      var year = m[3] ? +m[3] : +now.year, ms = Date.UTC(year, +m[2] - 1, +m[1], +m[4], +m[5]);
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
      var now = kyivParts(new Date()), nowMs = Date.UTC(+now.year, +now.month - 1, +now.day, +now.hour, +now.minute);
      var ageH = latestMs ? Math.round((nowMs - latestMs) / 3600000) : null;
      return { latestTime: latestTime, ageHours: ageH, isFresh: ageH !== null && ageH <= 36 };
    }

    function getUniqueSortedValues(list, fn) {
      var map = Object.create(null), out = [];
      for (var i = 0; i < (list || []).length; i++) {
        var v = String(fn(list[i]) || '').trim();
        if (v && !map[v]) { map[v] = true; out.push(v); }
      }
      out.sort().reverse(); return out;
    }
    function getLatestPeriodInList(list) { var v = getUniqueSortedValues(list, function (x) { return x && (x.period || (x.latest_date ? String(x.latest_date).slice(0, 7) : '')); }); return v.length ? v[0] : ''; }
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
      var el = $(id); if (!el) return;
      var sum = segs.reduce(function (a, b) { return a + (Number(b) || 0); }, 0);
      for (var i = 0; i < el.children.length && i < segs.length; i++) {
        el.children[i].style.width = (sum > 0 ? ((Number(segs[i]) || 0) / sum) * 100 : 0).toFixed(1) + '%';
      }
    }

    function renderAll() {
      var canals = getMergedCanals();

      // 1. ДП АМПУ (парсимо без розривів по крапці всередині дати/ініціалів!)
      var summaryNote = (state.canalQueues || []).map(function (q) { return q.summary_notes; }).find(Boolean) || '';
      var mBul = summaryNote.match(/^(№\s*[^\n]+?\d{2}\.\d{2}\.\d{4})/i);
      var mWork = summaryNote.match(/Працює портів:\s*([\d\/]+)/i);
      var mIce = summaryNote.match(/Лід:\s*([^.\n]+)/i);
      var mCraft = summaryNote.match(/Плавзасобів:\s*(\d+)/i);
      var mDisp = summaryNote.match(/Диспетчер:\s*([^\n]+?)\.?\s*$/i);
      var openCh = canals.filter(function (c) { return c.is_open; }).length;

      setText('ampu-bulletin-line', mBul ? ('Бюлетень ' + mBul[1]) : 'Оперативний стан портів і каналів');
      var canDate = getLatestDateInList(state.canalQueues);
      setText('ampu-fresh-pill', canDate ? ('АМПУ: ' + fmtUaDate(canDate)) : 'АМПУ');
      setText('ampu-working-ports', mWork ? mWork[1] : String(state.operatingPorts.length));
      setText('ampu-open-canals', openCh + '/' + canals.length);
      setText('ampu-ice-state', mIce ? mIce[1] : 'портів 0, каналів 0');
      setText('ampu-craft-count', mCraft ? mCraft[1] : '—');
      setText('ampu-dispatcher', mDisp ? ('Диспетчер: ' + mDisp[1]) : '');

      setText('operating-ports-heading', 'Діючі порти (' + state.operatingPorts.length + ')');
      setText('channels-heading', 'Канали та коридор (' + canals.length + ')');

      // Компактні однорядкові кнопки портів — усі 9 портів вміщуються без скролу!
      var f1 = document.createDocumentFragment();
      state.operatingPorts.forEach(function (p) {
        var b = document.createElement('button'); b.type = 'button'; b.className = 'list-row-btn';
        b.setAttribute('data-action', 'op-port'); b.setAttribute('data-id', p.id);
        var bc = (p.statusType === 'unrestricted' || p.statusType === 'open') ? 'badge-sage' : (p.statusType === 'closed' ? 'badge-error' : 'badge-amber');
        var shortMode = p.format.indexOf('24/7') !== -1 ? '24/7' : p.format;
        b.innerHTML = '<div class="port-line"><span class="port-name">' + esc(p.name) + '</span><span class="port-meta">' + esc(shortMode + ' · ' + p.berthsActive) + '</span></div><span class="badge ' + bc + '">' + esc(p.statusLabel) + '</span>';
        f1.appendChild(b);
      });
      $('operating-ports-list').replaceChildren(f1);

      var f2 = document.createDocumentFragment();
      canals.forEach(function (c) {
        var b = document.createElement('button'); b.type = 'button'; b.className = 'list-row-btn';
        b.setAttribute('data-action', 'channel'); b.setAttribute('data-id', c.channel_id);
        var meta = c.max_draft && c.max_draft !== '—' ? ('Осадка ' + c.max_draft) : c.reason;
        if (c.queue_total > 0) meta += ' · Черга: ' + c.queue_total + ' (' + c.queue_in + '/' + c.queue_out + ')';
        b.innerHTML = '<div class="row-main"><span class="row-name">' + esc(c.channel_name) + '</span><span class="row-meta">' + esc(meta) + '</span></div><span class="badge ' + (c.is_open ? 'badge-sage' : 'badge-error') + '">' + esc(c.status_text) + '</span>';
        f2.appendChild(b);
      });
      $('channels-list').replaceChildren(f2);

      var latestIncDate = getLatestDateInList(state.ampuIncidents);
      var latestIncs = latestIncDate ? state.ampuIncidents.filter(function (x) { return String(x.report_date || '') === latestIncDate; }) : [];
      setText('ampu-inc-total', state.ampuIncidents.length);
      setText('ampu-latest-inc', latestIncs.length
        ? ('Подія (' + fmtUaDate(latestIncDate) + '): ' + latestIncs[0].port_or_area + ' — ' + String(latestIncs[0].description || '').slice(0, 74) + '…')
        : 'Нових подій АМПУ за добу немає');

      // 2. КП МПРС
      var s = state.sar;
      setText('sar-distress-24h', s.distress24h); setText('sar-distress-ytd', fmtNum(s.distressYtd));
      setText('sar-ops-24h', s.ops24h); setText('sar-ops-ytd', fmtNum(s.opsYtd));
      setText('sar-rescued-24h', s.rescued24h); setText('sar-rescued-ytd', fmtNum(s.rescuedYtd));
      setText('sar-escort-24h', s.escort24h); setText('sar-escort-ytd', fmtNum(s.escortYtd));
      setText('sar-safety-24h', s.safety24h); setText('sar-safety-ytd', fmtNum(s.safetyYtd));
      setText('sar-units-ratio', s.unitsOnDuty + ' / ' + s.unitsTotal);
      setText('sar-units-ratio-hdr', s.unitsOnDuty + '/' + s.unitsTotal);
      var uTot = Number(s.unitsTotal) || 1, uPct = Math.round(((Number(s.unitsOnDuty) || 0) / uTot) * 100);
      setText('sar-units-pct', uPct + '%');
      $('sar-units-bar').style.width = Math.min(100, uPct) + '%';

      var sarInfo = getSarLatestInfo(), pill = $('mprs-fresh-pill');
      if (pill) {
        pill.classList.toggle('stale', !sarInfo.isFresh);
        pill.textContent = sarInfo.latestTime
          ? ('Звіт: ' + sarInfo.latestTime + (sarInfo.isFresh ? '' : ' · поза добою'))
          : ('Дата БД: ' + (state.reportDate || '—'));
      }

      // 3. Воєнні втрати
      var atk = state.attacksLatest || {}, vdm = state.vesselDamageMonitor, vdmSum = (vdm && vdm.summary) || null;
      setText('vdm-fresh-pill', vdm && vdm.asOfDate ? ('VDM: ' + fmtUaDate(vdm.asOfDate)) : 'VDM');
      setText('ext-damage-sub', 'DataPort (на ' + fmtUaDate(atk.attack_date || '') + ') · VesselDamageMonitor (' + (vdmSum ? vdmSum.totalIncidents + ' інц.' : '—') + ')');
      setText('ext-dmg-objects', fmtNum(atk.objects_damaged || 0));
      setText('ext-dmg-objects-sub', 'Δ ' + fmtDelta(atk.delta_objects || 0));
      setText('ext-dmg-vessels', fmtNum(vdmSum ? vdmSum.totalIncidents : (atk.vessels_damaged || 0)));
      setText('ext-dmg-vessels-sub', vdmSum ? ('унік. ' + vdmSum.uniqueVessels + ' · повт. ' + (vdmSum.repeatVessels != null ? vdmSum.repeatVessels : vdmSum.repeatHits)) : ('Δ ' + fmtDelta(atk.delta_vessels || 0)));
      setText('ext-dmg-sunk', fmtNum(vdmSum ? vdmSum.sunkOrGrounded : 0));
      setText('ext-dmg-sunk-sub', vdmSum ? ('ТФ: ' + vdmSum.commercialFleet + ' · в рейсі: ' + vdmSum.commercialDeparted) : '—');
      setText('ext-dmg-casualties', fmtNum(vdmSum ? vdmSum.casualtiesTotal : (atk.casualties || 0)));
      setText('ext-dmg-casualties-sub', vdmSum ? ('заг. ' + vdmSum.killed + ' · пор. ' + vdmSum.wounded + ' · зн. ' + vdmSum.missing) : 'DataPort');

      // 4. DataPort Економіка
      var latestCargoPer = getLatestPeriodInList(state.portCargoStats);
      var cargoRows = latestCargoPer ? state.portCargoStats.filter(function (r) { return r.period === latestCargoPer; }) : state.portCargoStats;
      var odessaKt = 0, danubeKt = 0, oExp = 0, dExp = 0, dGrain = 0;
      cargoRows.forEach(function (r) {
        var cl = classifyCluster(r.port_name, r.cluster_name), v = Number(r.total_kt) || 0;
        if (cl === 'Велика Одеса') { odessaKt += v; oExp += Number(r.export_kt) || 0; }
        else if (cl === 'Дунайський кластер') { danubeKt += v; dExp += Number(r.export_kt) || 0; dGrain += Number(r.grain_kt) || 0; }
      });
      var cDate = getLatestDateInList(cargoRows) || (state.dataportMeta && state.dataportMeta.cargoLatestDate) || latestCargoPer;
      setText('dp-fresh-pill', cDate ? ('Зріз: ' + fmtUaDate(cDate)) : 'Зріз: —');
      setText('ext-cargo-period', 'Період: ' + fmtUaDate(latestCargoPer || cDate) + ' · тис. тонн');
      setText('ext-cargo-odessa', fmtKt(odessaKt));
      setText('ext-cargo-odessa-sub', 'експ. ' + fmtKt(oExp) + ' тис. т');
      setText('ext-cargo-danube', fmtKt(danubeKt));
      setText('ext-cargo-danube-sub', 'експ. ' + fmtKt(dExp) + ' · зерн. ' + fmtKt(dGrain));
      updateRatioBar('ext-cargo-bar', [odessaKt, danubeKt]);

      var callsPer = getLatestPeriodInList(state.vesselCallsByPort);
      var callsRows = callsPer ? state.vesselCallsByPort.filter(function (r) { return r.period === callsPer; }) : state.vesselCallsByPort;
      var totCalls = 0, cO = 0, cD = 0;
      callsRows.forEach(function (r) {
        var cnt = Number(r.vessels_count) || 0; totCalls += cnt;
        var cl = classifyCluster(r.port_name, r.cluster_name);
        if (cl === 'Велика Одеса') cO += cnt; else if (cl === 'Дунайський кластер') cD += cnt;
      });
      setText('ext-calls-ports', fmtNum(totCalls));
      setText('ext-calls-ports-sub', 'В.О: ' + cO + ' / Дун: ' + cD);

      var corrPeriods = getUniqueSortedValues(state.corridorStats, function (r) { return r.period; });
      var corrUsedPer = '', corrOdessa = [];
      for (var ci = 0; ci < corrPeriods.length; ci++) {
        var candRows = state.corridorStats.filter(function (r) { return r.period === corrPeriods[ci] && classifyCluster(r.port_name) === 'Велика Одеса'; });
        if (candRows.length && candRows.some(function (r) { return (Number(r.vessels_count) || 0) > 0 || (Number(r.total_kt) || 0) > 0; })) {
          corrUsedPer = corrPeriods[ci]; corrOdessa = candRows; break;
        }
      }
      var corrVessels = corrOdessa.length ? corrOdessa.reduce(function (a, r) { return a + (Number(r.vessels_count) || 0); }, 0) : cO;
      var corrKt = corrOdessa.length ? corrOdessa.reduce(function (a, r) { return a + (Number(r.total_kt) || 0); }, 0) : odessaKt;
      setText('ext-calls-corridor', fmtNum(corrVessels));
      setText('ext-calls-corridor-sub', fmtKt(corrKt) + ' тис. т · ' + fmtUaDate(corrUsedPer || callsPer));

      var sulina = canals.find(function (c) { return c.channel_id === 'sulina'; });
      var bystre = canals.find(function (c) { return c.channel_id === 'bystre'; });
      setText('ext-sulina-queue', String(sulina ? sulina.queue_total : 0));
      setText('ext-canals-sub', 'Бистре: ' + (bystre ? bystre.passed_24h : 0) + ' за добу');
      setText('ext-calls-sub', 'Порти: ' + fmtUaDate(callsPer) + (canDate ? (' · Канали: ' + fmtUaDate(canDate)) : ''));

      // 5. Ярус 3: 4 картки безпеки
      var ports = state.allPortsRegistry;
      var pO = ports.filter(function (p) { return p.status === 'open'; }).length;
      var pC = ports.filter(function (p) { return p.status === 'closed'; }).length;
      var pI = ports.filter(function (p) { return p.status === 'inactive'; }).length;
      setText('sec-ports-total', ports.length);
      setText('sec-ports-open', pO); setText('sec-ports-closed', pC); setText('sec-ports-inactive', pI);
      updateRatioBar('sec-ports-bar', [pO, pC, pI]);

      var facs = state.portFacilities;
      var fO = facs.filter(function (f) { return f.status === 'open'; }).length;
      var fI = facs.filter(function (f) { return f.status === 'inactive'; }).length;
      setText('sec-fac-total', facs.length);
      setText('sec-fac-open', fO); setText('sec-fac-inactive', fI);
      setText('sec-fac-pct-lbl', fmtPct(fO, facs.length) + ' діючих →');
      updateRatioBar('sec-fac-bar', [fO, fI]);

      var acts = facs.filter(function (f) { return f.actValid; }).length;
      var pAct = facs.filter(function (f) { return f.planStatus === 'active'; }).length;
      var pIna = facs.filter(function (f) { return f.planStatus === 'inactive'; }).length;
      setText('sec-acts-count', acts); setText('sec-plans-active', pAct); setText('sec-plans-inactive', pIna);
      updateRatioBar('sec-docs-bar', [pAct, pIna]);

      var vTot = Number(state.vesselsSummary.total) || 0, vIssc = Number(state.vesselsSummary.isscIssued) || 0;
      setText('sec-vessels-count', vTot); setText('sec-issc-count', vIssc);
      setText('sec-issc-hint', fmtPct(vIssc, vTot) + ' ISSC →');
      updateRatioBar('sec-vessels-bar', [vIssc, Math.max(0, vTot - vIssc)]);

      // 6. Оперативна увага
      var limitedPorts = state.operatingPorts.filter(function (p) { return p.statusType !== 'unrestricted' && p.statusType !== 'open'; });
      var sulQ = sulina ? sulina.queue_total : 0;
      var iceCount = 0; if (mIce) { (mIce[1].match(/\d+/g) || []).forEach(function (x) { iceCount += Number(x) || 0; }); }

      var alerts = [
        [limitedPorts.length, limitedPorts.length === 1 ? ('Обмеження: ' + limitedPorts[0].name.replace(/МТП\s*/g, '')) : 'Порти з обмеженнями', 'warning', "openOperatingPortDetail('" + ((limitedPorts[0] && limitedPorts[0].id) || '') + "')"],
        [sulQ, 'Черга Суліни (' + (sulina ? (sulina.queue_in + ' вх / ' + sulina.queue_out + ' вих') : '') + ')', 'warning', "openVesselCallsModal('canals')"],
        [latestIncs.length, 'Інцидент АМПУ (' + fmtUaDate(latestIncDate) + ')', 'error', "openDamageRegistryModal('incidents')"],
        [iceCount, 'Льодові обмеження', 'cyan', "openVesselCallsModal('canals')"],
        [!sarInfo.isFresh && sarInfo.latestTime ? 1 : 0, 'Звіт МПРС від ' + sarInfo.latestTime + ' (потребує оновлення)', 'warning', "openSarKpiModal('distress')"]
      ].filter(function (a) { return a[0] > 0; });

      var nav = $('attention'), frag = document.createDocumentFragment();
      var lbl = document.createElement('b'); lbl.className = 't';
      lbl.textContent = alerts.length ? 'Оперативна увага' : 'Відхилень за добу немає';
      frag.appendChild(lbl);
      alerts.forEach(function (a) {
        var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'att';
        btn.style.setProperty('--c', 'var(--' + a[2] + ')'); btn.setAttribute('onclick', a[3]);
        btn.innerHTML = '<strong>' + a[0] + '</strong><span>' + esc(a[1]) + '</span>';
        frag.appendChild(btn);
      });
      nav.replaceChildren(frag);

      updateSyncStatusUI();
      fitScreen();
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
      var box = $('vscroll-box'), tbody = $('vscroll-body'), colSpan = (headersHtml.match(/<th\b/g) || []).length || 5, lastS = -1, lastE = -1;
      function paint() {
        var s = Math.max(0, Math.floor(box.scrollTop / ROW_H) - BUFFER);
        var e = Math.min(rowsData.length, s + Math.ceil((box.clientHeight || 420) / ROW_H) + BUFFER * 2);
        if (s === lastS && e === lastE) return; lastS = s; lastE = e;
        var html = s > 0 ? '<tr style="height:' + (s * ROW_H) + 'px"><td colspan="' + colSpan + '" style="padding:0;border:0"></td></tr>' : '';
        for (var i = s; i < e; i++) html += rowRenderFn(rowsData[i], i);
        var bot = (rowsData.length - e) * ROW_H;
        if (bot > 0) html += '<tr style="height:' + bot + 'px"><td colspan="' + colSpan + '" style="padding:0;border:0"></td></tr>';
        tbody.innerHTML = html;
      }
      var ticking = false;
      box.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(function () { ticking = false; paint(); }); } });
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
      var latest = values[0], html = '<option value="__latest__">Актуальна: ' + esc(fmtUaDate(latest)) + '</option>';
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
      var recent = allEvents.filter(function (ev) { var ms = parseKyivEventMs(ev && ev.time); return ms !== null && (nowMs - ms) <= 36 * 3600 * 1000 && (ms - nowMs) <= 3600 * 1000; });
      var toShow = recent.length ? recent : allEvents;
      var prefix = (!recent.length && allEvents.length) ? '<div class="notice-banner">За поточну добу (<strong>' + esc(today) + '</strong>) нових записів у БД не надходило (останній звіт: <strong>' + esc(allEvents[0].time) + '</strong>).</div>' : '';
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
        '<div class="detail-grid"><div class="detail-card"><span class="field-label">Статус</span><strong>' + esc(p.statusLabel) + '</strong></div>' +
        '<div class="detail-card"><span class="field-label">Режим</span><strong>' + esc(p.format) + '</strong></div>' +
        '<div class="detail-card"><span class="field-label">Причали</span><strong>' + esc(p.berthsActive) + '</strong></div>' +
        '<div class="detail-card"><span class="field-label">Макс. осадка</span><strong>' + esc(p.draftMax) + '</strong></div></div>' +
        '<div class="detail-card"><span class="field-label">Примітка</span><p>' + esc(p.note) + '</p></div>';
      setText('modal-footer-left', p.locode);
    }

    function openChannelDetail(id) {
      var c = getMergedCanals().find(function (x) { return x.channel_id === id; }); if (!c) return;
      state.modalMode = 'detail';
      showModalShell(c.channel_name, 'Режим судноплавства · ' + c.status_text, false, false);
      $('modal-body').innerHTML =
        '<div class="detail-grid"><div class="detail-card"><span class="field-label">Статус</span><span class="badge ' + (c.is_open ? 'badge-sage' : 'badge-error') + '">' + esc(c.status_text) + '</span></div>' +
        '<div class="detail-card"><span class="field-label">Осадка</span><strong>' + esc(c.max_draft) + '</strong></div>' +
        '<div class="detail-card"><span class="field-label">Прохід (24г) / Черга</span><strong>' + c.passed_24h + ' / ' + c.queue_total + '</strong></div></div>' +
        '<div class="detail-card"><span class="field-label">Опис</span><p>' + esc(c.reason) + '</p></div>';
      setText('modal-footer-left', c.channel_id);
    }

    function openPortsModal(f) { state.modalMode = 'ports'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Реєстр морських портів', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openFacilitiesModal(f) { state.modalMode = 'facilities'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Портові засоби (ISPS)', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openSecurityDocsModal(f) { state.modalMode = 'docs'; state.modalFilter = f || 'all'; state.modalSearch = ''; showModalShell('Акти SoCPF та плани PFSP', 'Станом на ' + formatDateNow(), true, false); renderActiveModalBody(); }
    function openCargoStatsModal(f) { state.modalMode = 'ext_cargo'; state.modalFilter = f || 'all'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Перевалка вантажів (DataPort)', 'Дата звернення: ' + formatDateNow(), true, true); renderActiveModalBody(); }
    function openVesselCallsModal(f) { state.modalMode = 'ext_calls'; state.modalFilter = f || 'ports'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Суднозаходи, Коридор та канали', 'Дата звернення: ' + formatDateNow(), true, true); renderActiveModalBody(); }
    function openDamageRegistryModal(f) { state.modalMode = 'ext_damage'; state.modalFilter = f || 'vdm'; state.modalPeriod = '__latest__'; state.modalSearch = ''; showModalShell('Уражена інфраструктура та судна', 'VesselDamageMonitor · DataPort · АМПУ · ISPS', true, true); renderActiveModalBody(); }

    function exportVdmCsv(rows) {
      var cols = ['Дата', 'Судно', 'IMO', 'Флот', 'Порт', 'Кластер', 'Статус', 'Засіб', 'Загиблих', 'Поранених', 'Зниклих', 'Повторно'];
      var csv = [cols.join(';')].concat(rows.map(function (r) {
        return [r.date, r.vessel, r.imo, r.fleetType, r.port, r.region, r.status, r.weapon, r.killed, r.wounded, r.missing, r.isRepeat ? 'Так' : 'Ні']
          .map(function (x) { return '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"'; }).join(';');
      })).join('\n');
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' }));
      a.download = 'vdm-incidents-' + formatDateNow() + '.csv'; a.click();
    }

    function renderActiveModalBody() {
      var q = state.modalSearch, body = $('modal-body');
      if (state.modalMode === 'ports') {
        populatePeriodSelect([], null);
        var ports = state.allPortsRegistry;
        renderTabs([{ key: 'all', label: 'Усі (' + ports.length + ')' }, { key: 'open', label: 'Відкриті (' + ports.filter(function (p) { return p.status === 'open'; }).length + ')' }, { key: 'closed', label: 'Закриті (' + ports.filter(function (p) { return p.status === 'closed'; }).length + ')' }, { key: 'inactive', label: 'Неактивні (' + ports.filter(function (p) { return p.status === 'inactive'; }).length + ')' }]);
        var fp = ports.filter(function (p) { return (state.modalFilter === 'all' || p.status === state.modalFilter) && matchesQ([p.name, p.locode, p.basin], q); });
        renderVirtualizedTable(body, '<th>Порт</th><th>Код</th><th>Басейн</th><th>Статус</th><th class="num-cell">ПЗ</th><th>Примітка</th>', fp, function (p) {
          var bc = p.status === 'open' ? 'badge-sage' : (p.status === 'closed' ? 'badge-amber' : 'badge-muted');
          return '<tr><td><strong>' + esc(p.name) + '</strong></td><td>' + esc(p.locode) + '</td><td>' + esc(p.basin) + '</td><td><span class="badge ' + bc + '">' + esc(p.statusLabel) + '</span></td><td class="num-cell">' + p.facilities + '</td><td>' + esc(p.note) + '</td></tr>';
        }, 'Нічого не знайдено', 'Змініть запит.');
        setText('modal-footer-left', 'Портів: ' + fp.length);
      } else if (state.modalMode === 'facilities' || state.modalMode === 'docs') {
        populatePeriodSelect([], null);
        var facs = state.portFacilities;
        renderTabs(state.modalMode === 'facilities'
          ? [{ key: 'all', label: 'Усі (' + facs.length + ')' }, { key: 'open', label: 'Відкриті (' + facs.filter(function (f) { return f.status === 'open'; }).length + ')' }, { key: 'inactive', label: 'Неактивні (' + facs.filter(function (f) { return f.status === 'inactive'; }).length + ')' }]
          : [{ key: 'all', label: 'Усі (' + facs.length + ')' }, { key: 'acts', label: 'Акти SoCPF (' + facs.filter(function (f) { return f.actValid; }).length + ')' }, { key: 'active_plans', label: 'Діючі PFSP (' + facs.filter(function (f) { return f.planStatus === 'active'; }).length + ')' }, { key: 'inactive_plans', label: 'Недіючі PFSP (' + facs.filter(function (f) { return f.planStatus === 'inactive'; }).length + ')' }]);
        var ff = facs.filter(function (f) {
          var ok = state.modalFilter === 'all' || (state.modalMode === 'facilities' && f.status === state.modalFilter) || (state.modalFilter === 'acts' && f.actValid) || (state.modalFilter === 'active_plans' && f.planStatus === 'active') || (state.modalFilter === 'inactive_plans' && f.planStatus === 'inactive');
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
          return (!cPer || cPer === '__all__' || r.period === cPer) && (state.modalFilter === 'all' || (state.modalFilter === 'great_odessa' && cl === 'Велика Одеса') || (state.modalFilter === 'danube' && cl === 'Дунайський кластер')) && matchesQ([r.port_name, cl, r.period], q);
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
        var vdm = state.vesselDamageMonitor, vdmCount = (vdm && vdm.incidents) ? vdm.incidents.length : 0;
        renderTabs([{ key: 'vdm', label: 'VesselDamageMonitor (' + vdmCount + ')' }, { key: 'attacks', label: 'Атаки · DataPort (' + state.attacksRecent.length + ')' }, { key: 'incidents', label: 'АМПУ (' + state.ampuIncidents.length + ')' }, { key: 'isps_inactive', label: 'ПЗ ISPS (' + state.portFacilities.filter(function (f) { return f.status === 'inactive'; }).length + ')' }]);
        if (state.modalFilter === 'vdm') {
          populatePeriodSelect([], null);
          if (!vdm || !vdm.incidents || !vdm.incidents.length) {
            body.innerHTML = '<div class="notice-banner"><strong>VesselDamageMonitor: дані завантажуються</strong></div>';
          } else {
            var years = getUniqueSortedValues(vdm.incidents, function (x) { return x.year; });
            var regions = getUniqueSortedValues(vdm.incidents, function (x) { return x.region; });
            var fInc = vdm.incidents.filter(function (r) {
              if (state.vdmFilter.year !== 'all' && r.year !== state.vdmFilter.year) return false;
              if (state.vdmFilter.region !== 'all' && r.region !== state.vdmFilter.region) return false;
              if (state.vdmFilter.onlyCas && (r.casualties || 0) <= 0) return false;
              if (state.vdmFilter.onlyRepeat && !r.isRepeat) return false;
              return matchesQ([r.vessel, r.imo, r.port, r.region, r.weapon, r.status], q);
            });
            var sm = vdm.summary || {}, topP = (vdm.topPorts || []).slice(0, 6), maxP = topP.length ? topP[0].count : 1;
            var dyn = vdm.yearlyDynamics || [], maxY = dyn.reduce(function (m, x) { return Math.max(m, x.total || 0); }, 1);
            var prefix =
              '<div class="detail-grid">' +
                '<div class="detail-card"><span class="field-label">Усього інцидентів</span><strong style="font-size:1.35rem">' + fmtNum(sm.totalIncidents) + '</strong><span class="field-label">Унік.: ' + sm.uniqueVessels + ' · Повт.: ' + (sm.repeatVessels != null ? sm.repeatVessels : sm.repeatHits) + '</span></div>' +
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
            renderVirtualizedTable(body, '<th>Дата</th><th>Судно</th><th>IMO</th><th>Порт / Регіон</th><th>Засіб</th><th>Статус</th><th class="num-cell">Постр.</th>', fInc, function (r) {
              return '<tr><td style="white-space:nowrap">' + esc(fmtUaDate(r.date)) + '</td><td><strong>' + esc(r.vessel) + '</strong>' + (r.isRepeat ? ' <span class="badge badge-amber">повтор</span>' : '') + '</td><td>' + esc(r.imo || '—') + '</td><td>' + esc(r.port) + '</td><td>' + esc(r.weapon) + '</td><td>' + esc(r.status) + '</td><td class="num-cell">' + (r.casualties || 0) + '</td></tr>';
            }, 'Записів не знайдено', 'Змініть фільтри.', prefix);
            $('vdm-yr').onchange = function (e) { state.vdmFilter.year = e.target.value; renderActiveModalBody(); };
            $('vdm-reg').onchange = function (e) { state.vdmFilter.region = e.target.value; renderActiveModalBody(); };
            $('vdm-cas').onchange = function (e) { state.vdmFilter.onlyCas = e.target.checked; renderActiveModalBody(); };
            $('vdm-rep').onchange = function (e) { state.vdmFilter.onlyRepeat = e.target.checked; renderActiveModalBody(); };
            $('vdm-csv-btn').onclick = function () { exportVdmCsv(fInc); };
            setText('modal-footer-left', 'VesselDamageMonitor: ' + fInc.length + ' з ' + vdmCount);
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
      showModalShell('Стан підключень та транспорту', 'Режим: ' + state.syncMode + ' · Транспорт: ' + state.transportMode, false, false);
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
      var rows = all.filter(function (d) { return cfg.tables.some(function (t) { return String(d.table || '').indexOf(t) !== -1; }); });
      renderVirtualizedTable($('modal-body'), '<th>Таблиця</th><th>Статус</th><th class="num-cell">Рядків</th><th>Примітка</th>', rows, function (d) {
        return '<tr><td><strong>' + esc(d.table) + '</strong></td><td><span class="badge ' + (d.ok ? 'badge-sage' : 'badge-error') + '">' + (d.ok ? 'OK' : 'Помилка') + '</span></td><td class="num-cell">' + d.rows + '</td><td>' + esc(d.note) + '</td></tr>';
      }, 'Немає даних', 'Перевірте синхронізацію.');
    }

    async function fetchOptimizedSnapshot() {
      if (window.location && window.location.protocol === 'file:') return false;
      try {
        var cached = await IdbStore.get('snapshot');
        if (cached && cached.rootHash && cached.data) {
          try {
            var pResp = await fetch('./dashboard-patch.json', { cache: 'no-store' });
            if (pResp.ok) {
              var patch = await pResp.json();
              if (patch && patch.baseHash === cached.rootHash && Array.isArray(patch.ops) && patch.ops.length <= 40) {
                var patched = patch.ops.length ? await WorkerEngine.run('applyPatch', { base: cached.data, ops: patch.ops }) : cached.data;
                if (patched && Array.isArray(patched.corridorStats) && patched.corridorStats.length) {
                  state.transportMode = 'rfc6902-patch (' + patch.ops.length + ' ops)'; applyDataset(patched);
                  await IdbStore.set('snapshot', { data: patched, rootHash: patch.targetHash || state.merkleRoot });
                  return true;
                }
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
              state.transportMode = 'msgpack'; applyDataset(decoded);
              await IdbStore.set('snapshot', { data: decoded, rootHash: (decoded._merkle && decoded._merkle.root) || '' });
              return true;
            }
          }
        } catch (e) {}
        var jResp = await fetch('./dashboard-data.json', { cache: 'no-store' });
        if (jResp.ok) {
          var parsed = await WorkerEngine.run('parseJson', await jResp.text());
          state.transportMode = 'json'; applyDataset(parsed);
          await IdbStore.set('snapshot', { data: parsed, rootHash: (parsed._merkle && parsed._merkle.root) || '' });
          return true;
        }
      } catch (e) {}
      return false;
    }

    async function fetchSupabase(cfg, path, schema) {
      var base = cfg.url.replace(/\/+$/, ''), h = { apikey: cfg.anonKey, Accept: 'application/json' };
      if (cfg.anonKey.split('.').length === 3) h.Authorization = 'Bearer ' + cfg.anonKey;
      if (schema && schema !== 'public') h['Accept-Profile'] = schema;
      var resp = await fetch(base + '/rest/v1/' + path, { cache: 'no-store', headers: h });
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      return resp.json();
    }

    async function loadLiveVdm() {
      var vUrl = (ui.vdmUrl || '').trim(), vKey = (ui.vdmKey || '').trim(), vTbl = (ui.vdmTable || 'vessel_incidents').trim();
      if (!vUrl || !vKey) return;
      try {
        var raw = await fetchSupabase({ url: vUrl, anonKey: vKey }, vTbl + '?select=*&limit=2000', 'public');
        if (!Array.isArray(raw) || !raw.length) return;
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
          if (imo) return 'IMO:' + imo; if (mmsi) return 'MMSI:' + mmsi;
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
          [['один|одного|одному','1'],['два|двоє|двох','2'],['три|троє|трьох','3'],['чотири|чотирьох','4'],["п['’]?ять|п['’]?ятьох",'5'],['шість|шістьох|шістьом','6'],['сім|сімох','7'],['вісім|вісьмох','8'],["дев['’]?ять|дев['’]?ятьох",'9'],['десять|десятьох','10']]
            .forEach(function (w) { txt = txt.replace(new RegExp('(^|[\\s(,;:])(?:' + w[0] + ')(?=[\\s),.;:]|$)', 'gi'), '$1' + w[1]); });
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
        var hits = Object.create(null), kSum = 0, wSum = 0, mSum = 0, sg = 0, cf = 0, dep = 0, vs = 0, yrMap = Object.create(null), ptMap = Object.create(null);
        var incs = raw.map(function (r, idx) {
          var vraw = String(r.vessel_raw || '').trim(), lraw = String(r.location_raw || '').trim(), draw = String(r.damage_raw || '').trim(), craw = String(r.casualties_raw || '').trim(), mraw = String(r.measures_raw || '').trim();
          var ids = vdmIds(vraw), vk = vdmKey(ids.name, ids.imo, ids.mmsi); hits[vk] = (hits[vk] || 0) + 1;
          var dt = ''; var dm = (draw + ' ' + lraw + ' ' + vraw).match(/(\d{2})\.(\d{2})\.(\d{4})/); if (dm) dt = dm[3] + '-' + dm[2] + '-' + dm[1];
          var yr = String(r.year || dt.slice(0, 4) || 'Інше'); if (!dt && /^\d{4}$/.test(yr)) dt = yr + '-01-01';
          var pt = String((lraw.split(/[,\n;]/)[0]) || 'Не вказано').trim(), reg = classifyCluster(pt + ' ' + lraw + ' ' + (r.sheet || ''));
          var fl = String(r.category_from_color || '') || (/(тф|торгов|балкер|танкер|суховантаж)/i.test(vraw) ? 'ТФ' : 'ДФ');
          var stTxt = (String(r.status_raw || '') + ' ' + mraw + ' ' + draw).toLowerCase().replace(/загроза\s+затоплення[^.\n;]{0,30}відсутн[а-яіїєґ']*/gi, ' ');
          var st = /(затонул|лягло на ґрунт|ліг на грунт|перекинул)/.test(stTxt) || r.status_fill === '#D0CECE' ? 'Затонуло / На ґрунті' :
                   /(захоплене|зникла з радару|невідоме)/.test(stTxt) ? 'Захоплено / Невідомо' :
                   /(вийшло з порту|вийшов з порту|вийшло в рейс|в експлуатації|відремонтовано)/.test(stTxt) ? 'Вийшло з порту / В експлуатації' : 'На плаву (в порту / відстій)';
          var wp = /бпла|дрон|шахед/i.test(draw) ? 'БПЛА' : /ракет|іскандер|оникс|х-/i.test(draw) ? 'Ракета' : /мін/i.test(draw) ? 'Міна' : /каб|авіа/i.test(draw) ? 'КАБ' : (draw.split(/[,\n;.]/)[0].slice(0, 40) || '—');
          var cas = vdmCas(craw, draw); kSum += cas.k; wSum += cas.w; mSum += cas.m;
          if (fl === 'ТФ') { cf++; if (st === 'Вийшло з порту / В експлуатації') dep++; }
          if (st === 'Затонуло / На ґрунті') sg++;
          if (st === 'Затонуло / На ґрунті' || st === 'Захоплено / Невідомо' || cas.k > 0 || cas.m > 0) vs++;
          yrMap[yr] = (yrMap[yr] || 0) + 1; ptMap[pt] = (ptMap[pt] || 0) + 1;
          return { id: r.id || r.seq || ('VDM-' + idx), date: dt, year: yr, vessel: ids.name, vKey: vk, imo: ids.imo, fleetType: fl, port: pt, region: reg, status: st, weapon: wp, killed: cas.k, wounded: cas.w, missing: cas.m, casualties: cas.k + cas.w + cas.m, isRepeat: false };
        });
        var repV = 0, repH = 0; Object.keys(hits).forEach(function (k) { if (hits[k] >= 2) { repV++; repH += hits[k] - 1; } });
        incs.forEach(function (x) { x.isRepeat = hits[x.vKey] >= 2; });
        incs.sort(function (a, b) { return (b.year + b.date).localeCompare(a.year + a.date); });
        var prevAsOf = (state.vesselDamageMonitor && state.vesselDamageMonitor.asOfDate) || '16.12.2026';
        state.vesselDamageMonitor = {
          source: 'VesselDamageMonitor (' + vTbl + ')', asOfDate: prevAsOf,
          summary: { totalIncidents: incs.length, uniqueVessels: Object.keys(hits).length, repeatVessels: repV, repeatHits: repH, commercialFleet: cf, commercialDeparted: dep, sunkOrGrounded: sg, verySeriousImo: vs, casualtiesTotal: kSum + wSum + mSum, killed: kSum, wounded: wSum, missing: mSum },
          yearlyDynamics: Object.keys(yrMap).sort().map(function (y) { return { year: y, total: yrMap[y] }; }),
          topPorts: Object.keys(ptMap).map(function (pt) { return { port: pt, count: ptMap[pt] }; }).sort(function (a, b) { return b.count - a.count; }).slice(0, 10),
          incidents: incs
        };
        state.syncDiagnostics.push({ table: 'VesselDamageMonitor (' + vTbl + ')', ok: true, rows: incs.length, note: 'Live VDM' });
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
        { table: 'sar_kpi_events', q: 'sar_kpi_events?select=*&order=id.desc' },
        { table: 'vessel_breakdown', q: 'vessel_breakdown?select=*&order=sort_order.asc' },
        { table: 'convention_vessels', q: 'convention_vessels?select=*&order=id.asc' }
      ];
      var res = await Promise.allSettled(specs.map(function (s) { return fetchSupabase(SUPABASE_CONFIG, s.q, 'public'); }));
      var diag = [], okCnt = 0, byT = {};
      specs.forEach(function (sp, i) {
        if (res[i].status === 'fulfilled' && Array.isArray(res[i].value)) {
          byT[sp.table] = res[i].value; okCnt++; diag.push({ table: sp.table, ok: true, rows: res[i].value.length, note: 'OK' });
        } else { diag.push({ table: sp.table, ok: false, rows: 0, note: (res[i].reason && res[i].reason.message) || 'Error' }); }
      });

      var extRes = await Promise.allSettled([
        fetchSupabase(SUPABASE_CONFIG, 'v_canal_queues?select=*', 'ops_hub'),
        fetchSupabase(SUPABASE_CONFIG, 'v_ampu_incidents?select=*', 'ops_hub'),
        fetchSupabase(SUPABASE_CONFIG, 'v_mprs_indicators?select=*', 'ops_hub'),
        fetchSupabase(SUPABASE_CONFIG, 'v_operational_reports?select=*', 'ops_hub')
      ]);
      if (extRes[0].status === 'fulfilled' && Array.isArray(extRes[0].value) && extRes[0].value.length) state.canalQueues = extRes[0].value;
      if (extRes[1].status === 'fulfilled' && Array.isArray(extRes[1].value) && extRes[1].value.length) state.ampuIncidents = extRes[1].value;
      if (extRes[2].status === 'fulfilled' && Array.isArray(extRes[2].value) && extRes[2].value.length) state.opsMprsIndicators = extRes[2].value;
      if (extRes[3].status === 'fulfilled' && Array.isArray(extRes[3].value) && extRes[3].value.length) state.opsOperationalReports = extRes[3].value;
      ['ops_hub.v_canal_queues', 'ops_hub.v_ampu_incidents', 'ops_hub.v_mprs_indicators', 'ops_hub.v_operational_reports'].forEach(function (nm, idx) {
        diag.push({ table: nm, ok: extRes[idx].status === 'fulfilled', rows: extRes[idx].status === 'fulfilled' ? extRes[idx].value.length : 0, note: extRes[idx].status === 'fulfilled' ? 'OK' : extRes[idx].reason.message });
      });

      state.syncDiagnostics = diag;
      if (okCnt === 0) { state.syncMode = 'offline-fallback'; return false; }

      var p = {};
      if (byT.sar_metrics && byT.sar_metrics[0]) {
        var m = byT.sar_metrics[0];
        p.reference_date = m.reference_date; p.ministry = m.ministry; p.department = m.department;
        p.sar = { distress24h: +m.distress_24h || 0, distressYtd: +m.distress_ytd || 0, ops24h: +m.ops_24h || 0, opsYtd: +m.ops_ytd || 0, rescued24h: +m.rescued_24h || 0, rescuedYtd: +m.rescued_ytd || 0, escort24h: +m.escort_24h || 0, escortYtd: +m.escort_ytd || 0, safety24h: +m.safety_24h || 0, safetyYtd: +m.safety_ytd || 0, unitsOnDuty: +m.units_on_duty || 0, unitsTotal: +m.units_total || 1 };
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
          var k = ev.kpi_key; if (!km[k]) km[k] = { title: ev.kpi_title || k, events: [] };
          km[k].events.push({ time: ev.event_time, vessel: ev.vessel, channel: ev.channel, action: ev.action_text, status: ev.status_label });
        });
        Object.keys(km).forEach(function (k) { km[k].events.sort(function (a, b) { return (parseKyivEventMs(b.time) || 0) - (parseKyivEventMs(a.time) || 0); }); });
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
      var btn = $('ops-sync-label'); if (!btn) return;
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
      await fetchOptimizedSnapshot(); await loadLiveSupabase(); updateClock(true); renderAll();
    }

    var darkMq = window.matchMedia('(prefers-color-scheme: dark)');
    function applyUI() {
      var root = document.documentElement, dark = ui.mode === 'dark' || (ui.mode === 'auto' && darkMq.matches);
      root.dataset.mode = dark ? 'dark' : 'light';
      ['tone', 'modal', 'strip', 'sql', 'blkAmpu', 'blkMprs', 'blkCargo', 'blkCalls', 'blkDamage', 'blkPorts'].forEach(function (k) { root.dataset[k] = ui[k]; });
      root.style.setProperty('--primary', ui.accent); root.style.setProperty('--us', ui.scale);
      if (AUTO_REFRESH_PERIOD !== +ui.period) { AUTO_REFRESH_PERIOD = +ui.period; state.countdown = AUTO_REFRESH_PERIOD; updateAutoRefreshUI(); }
      document.querySelectorAll('[data-k]').forEach(function (el) {
        if (el.type === 'checkbox') el.checked = ui[el.dataset.k] !== '0'; else el.value = ui[el.dataset.k] || '';
      });
      document.querySelectorAll('[data-accent]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.accent === ui.accent); });
      fitScreen();
    }
    function saveUI() { try { localStorage.setItem(UI_KEY, JSON.stringify(ui)); } catch (e) {} applyUI(); }
    function openSettings() { $('settings-dialog').showModal(); }
    function fitScreen() {
      var root = document.documentElement, fit = 1; root.style.setProperty('--fit', fit);
      if (window.innerWidth <= 1080) return;
      function over() {
        return Array.prototype.some.call(document.querySelectorAll('.dashboard-shell,.panel,.kpi-tile,.ext-tile'), function (el) {
          return el.offsetParent && (el.scrollHeight > el.clientHeight + 2);
        });
      }
      while (fit > .76 && over()) { fit -= .03; root.style.setProperty('--fit', fit.toFixed(2)); }
    }

    async function init() {
      try { applyDataset(JSON.parse($('fallback-dashboard-data').textContent)); } catch (e) {}
      applyUI();
      await fetchOptimizedSnapshot();
      await loadLiveSupabase();
      updateClock(true);
      renderAll();
      updateAutoRefreshUI();

      $('operating-ports-list').addEventListener('click', function (ev) { var b = ev.target.closest('[data-action="op-port"]'); if (b) openOperatingPortDetail(b.getAttribute('data-id')); });
      $('channels-list').addEventListener('click', function (ev) { var b = ev.target.closest('[data-action="channel"]'); if (b) openChannelDetail(b.getAttribute('data-id')); });
      $('modal-tabs').addEventListener('click', function (ev) { var b = ev.target.closest('[data-filter]'); if (b) { state.modalFilter = b.getAttribute('data-filter'); state.modalPeriod = '__latest__'; renderActiveModalBody(); } });
      document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && $('modal-backdrop').classList.contains('open')) closeModal(); });

      var dlg = $('settings-dialog'), vdmDirty = false;
      dlg.addEventListener('input', function (ev) {
        var k = ev.target.dataset.k; if (!k) return;
        ui[k] = ev.target.type === 'checkbox' ? (ev.target.checked ? '1' : '0') : ev.target.value;
        if (/^vdm/.test(k)) vdmDirty = true;
        saveUI();
      });
      dlg.addEventListener('click', function (ev) {
        if (ev.target.dataset.accent) { ui.accent = ev.target.dataset.accent; saveUI(); }
        if (ev.target.id === 'set-reset') { ui = Object.assign({}, UI_DEF); saveUI(); }
        if (ev.target === dlg) dlg.close();
      });
      dlg.addEventListener('close', function () { if (vdmDirty) { vdmDirty = false; manualRefresh(); } });
      darkMq.addEventListener('change', applyUI); window.addEventListener('resize', fitScreen);

      setInterval(function () {
        updateClock(false);
        if (state.autoRefresh) {
          state.countdown -= 1;
          if (state.countdown <= 0) { state.countdown = AUTO_REFRESH_PERIOD; loadLiveSupabase().then(function () { updateClock(true); renderAll(); }); }
          updateAutoRefreshUI();
        }
      }, 1000);
    }

    window.openSettings = openSettings; window.toggleAutoRefresh = toggleAutoRefresh; window.manualRefresh = manualRefresh;
    window.openSyncDiagnosticsModal = openSyncDiagnosticsModal; window.openBlockDiagnosticsModal = openBlockDiagnosticsModal;
    window.openPortsModal = openPortsModal; window.openFacilitiesModal = openFacilitiesModal; window.openSecurityDocsModal = openSecurityDocsModal;
    window.openSarKpiModal = openSarKpiModal; window.openSarDetailsModal = openSarDetailsModal; window.openVesselsModal = openVesselsModal;
    window.openCargoStatsModal = openCargoStatsModal; window.openVesselCallsModal = openVesselCallsModal; window.openDamageRegistryModal = openDamageRegistryModal;
    window.openOperatingPortDetail = openOperatingPortDetail; window.openChannelDetail = openChannelDetail;
    window.closeModal = closeModal; window.handleBackdropClick = handleBackdropClick;
    window.onModalSearch = onModalSearch; window.onModalPeriodChange = onModalPeriodChange;

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  })();
  </script>
</body>
</html>
"""


def main() -> None:
    root = Path(__file__).resolve().parent
    probe_mprs_sources()

    idx = root / "index.html"
    old_idx = idx.read_text(encoding="utf-8") if idx.exists() else ""
    vdm_url = "https://ogopbpmxpxjzvzktxder.supabase.co"
    m_key = re.search(r"vdmKey:\s*'([^']+)'", old_idx)
    vdm_key = m_key.group(1) if m_key else "sb_publishable_TW3_RvzDwi2GTaTwFNQz9Q_u3wAwLiw"
    m_fb = re.search(r'<script\s+id="fallback-dashboard-data"\s+type="application/json">(.*?)</script>', old_idx, flags=re.DOTALL)
    fb_json = m_fb.group(1).strip() if m_fb else "{}"

    idx.write_text(
        INDEX_HTML.replace("__VDM_URL__", vdm_url).replace("__VDM_KEY__", vdm_key).replace("__FALLBACK_JSON__", fb_json),
        encoding="utf-8",
    )
    print("\nOK: index.html перезібрано у 3-ярусну 12-колонкову професійну верстку.")
    subprocess.run([sys.executable, str(root / "scripts" / "sync_script.py")], check=True)


if __name__ == "__main__":
    main()