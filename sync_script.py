def _aggregate_dataport_direct(dp_url: str, dp_key: str) -> dict[str, Any]:
    """Читає останні завантажені дані з DataPort (з пагінацією) та фіксує дату актуальності кожного зрізу."""
    out: dict[str, Any] = {}
    meta: dict[str, str] = {}

    cargo_rows = _try_fetch_optional_table(dp_url, dp_key, "v_cargo_analytics", "fact_id.asc")
    if cargo_rows is not None:
        agg: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
            lambda: {
                "latest_date": "",
                "total_kt": 0.0,
                "export_kt": 0.0,
                "import_kt": 0.0,
                "transit_kt": 0.0,
                "cabotage_kt": 0.0,
                "grain_kt": 0.0,
                "prev_year_kt": 0.0,
            }
        )
        max_cargo_date = ""
        for r in cargo_rows:
            unit = str(r.get("unit") or "тис. тонн")
            if "teu" in unit.lower():
                continue
            port = str(r.get("port_name") or "").strip()
            if not port:
                continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_cargo_date:
                max_cargo_date = rdate
            cluster = _classify_cluster(port, r.get("cluster"))
            period = str(r.get("period_str") or rdate[:7])
            vol = float(r.get("volume") or 0.0)
            prev_yr = float(r.get("volume_prev_year") or 0.0)
            direction = str(r.get("direction") or "").lower()
            grp = (str(r.get("group_level_1") or "") + " " + str(r.get("group_level_2") or "")).lower()

            bucket = agg[(port, cluster, period)]
            if rdate > bucket["latest_date"]:
                bucket["latest_date"] = rdate
            bucket["total_kt"] += vol
            bucket["prev_year_kt"] += prev_yr
            if "експорт" in direction:
                bucket["export_kt"] += vol
            elif "імпорт" in direction:
                bucket["import_kt"] += vol
            elif "транзит" in direction:
                bucket["transit_kt"] += vol
            elif "внутр" in direction:
                bucket["cabotage_kt"] += vol
            if "зерн" in grp or "хліб" in grp:
                bucket["grain_kt"] += vol

        stats = [
            {
                "port_name": k[0],
                "cluster_name": k[1],
                "period": k[2],
                "latest_date": v["latest_date"],
                **{mk: round(float(mv), 2) for mk, mv in v.items() if mk != "latest_date"},
            }
            for k, v in agg.items()
        ]
        stats.sort(key=lambda x: (x["period"], x["total_kt"]), reverse=True)
        out["portCargoStats"] = stats
        if max_cargo_date:
            meta["cargoLatestDate"] = max_cargo_date
        print(f"DataPort: aggregated {len(cargo_rows)} rows -> {len(stats)} portCargoStats slices (latest={max_cargo_date}).")

    v_rows = _try_fetch_optional_table(dp_url, dp_key, "v_port_vessels", "report_date.desc,port_name.asc")
    if v_rows is not None:
        v_agg: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
            lambda: {"vessels_count": 0, "latest_date": ""}
        )
        max_calls_date = ""
        for r in v_rows:
            port = str(r.get("port_name") or "").strip()
            if not port:
                continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_calls_date:
                max_calls_date = rdate
            cluster = _classify_cluster(port, r.get("cluster"))
            period = str(r.get("period_str") or rdate[:7])
            b = v_agg[(port, cluster, period)]
            b["vessels_count"] += int(r.get("vessels_count") or 0)
            if rdate > b["latest_date"]:
                b["latest_date"] = rdate
        calls = [
            {
                "port_name": k[0],
                "cluster_name": k[1],
                "period": k[2],
                "latest_date": v["latest_date"],
                "vessels_count": v["vessels_count"],
            }
            for k, v in v_agg.items()
        ]
        calls.sort(key=lambda x: (x["period"], x["vessels_count"]), reverse=True)
        out["vesselCallsByPort"] = calls
        if max_calls_date:
            meta["callsLatestDate"] = max_calls_date
        print(f"DataPort: aggregated {len(v_rows)} rows -> {len(calls)} vesselCallsByPort slices (latest={max_calls_date}).")

    cc_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_cargo", "report_date.desc,port_name.asc")
    cv_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_vessels", "report_date.desc,port_name.asc")
    if cc_rows is not None or cv_rows is not None:
        c_ports: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"total_explicit": 0.0, "total_all": 0.0, "grain_kt": 0.0, "vessels_count": 0, "latest_date": ""}
        )
        max_corr_date = ""
        for r in cc_rows or []:
            port = str(r.get("port_name") or "").strip()
            if not port:
                continue
            rdate = str(r.get("report_date") or "")[:10]
            if rdate > max_corr_date:
                max_corr_date = rdate
            if rdate > c_ports[port]["latest_date"]:
                c_ports[port]["latest_date"] = rdate
            mt = str(r.get("metric_type") or "").lower()
            vol = float(r.get("volume") or 0.0)
            c_ports[port]["total_all"] += vol
            if re.search(r"(всього|total|загалом)", mt):
                c_ports[port]["total_explicit"] += vol
            if re.search(r"(зерн|grain)", mt):
                c_ports[port]["grain_kt"] += vol
        for r in cv_rows or []:
            port = str(r.get("port_name") or "").strip()
            if port:
                rdate = str(r.get("report_date") or "")[:10]
                if rdate > max_corr_date:
                    max_corr_date = rdate
                if rdate > c_ports[port]["latest_date"]:
                    c_ports[port]["latest_date"] = rdate
                c_ports[port]["vessels_count"] += int(r.get("vessels_count") or 0)

        corr_list = [
            {
                "port_name": p,
                "latest_date": d["latest_date"],
                "total_kt": round(d["total_explicit"] if d["total_explicit"] > 0 else d["total_all"], 2),
                "grain_kt": round(d["grain_kt"], 2),
                "vessels_count": d["vessels_count"],
            }
            for p, d in c_ports.items()
        ]
        corr_list.sort(key=lambda x: x["total_kt"], reverse=True)
        out["corridorStats"] = corr_list
        if max_corr_date:
            meta["corridorLatestDate"] = max_corr_date

    atk_rows = _try_fetch_optional_table(dp_url, dp_key, "fact_corridors_attacks", "attack_date.desc")
    if atk_rows:
        out["attacksRecent"] = atk_rows[:30]
        out["attacksLatest"] = atk_rows[0]
        if atk_rows[0].get("attack_date"):
            meta["attacksLatestDate"] = str(atk_rows[0]["attack_date"])[:10]

    out["dataportMeta"] = meta
    return out
