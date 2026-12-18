# fix_vdm_exact_2.py
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

ORG = "miwt-dmvvt-ua"
VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def get_text(url: str) -> str:
    with urlopen(Request(url, headers={"User-Agent": "miwt-ops-dashboard"}), timeout=20) as r:
        return r.read().decode("utf-8", errors="replace")


def main() -> None:
    root = Path(__file__).resolve().parent

    # 1. Виправляємо відступи для TEU і Номенклатури у scripts/sync_script.py
    sync_p = root / "scripts" / "sync_script.py"
    s = sync_p.read_text(encoding="utf-8")
    if "cargoNomenclature" not in s:
        s = s.replace(
            '        max_d = ""\n        for r in cargo_rows:\n            if "teu" in str(r.get("unit") or "тис. тонн").lower():\n                continue',
            '        max_d = ""\n        teu_total = 0.0\n        cargo_groups: dict[str, float] = defaultdict(float)\n        for r in cargo_rows:\n            unit_low = str(r.get("unit") or "тис. тонн").lower()\n            if "teu" in unit_low:\n                teu_total += float(r.get("volume") or 0.0)\n                continue',
            1,
        )
        s = s.replace(
            '            if "зерн" in (str(r.get("group_level_1") or "") + " " + str(r.get("group_level_2") or "")).lower():\n                b["grain_kt"] += vol',
            '            g1 = str(r.get("group_level_1") or "Інше").strip()\n            if rdate[:7] == max_d[:7]:\n                cargo_groups[g1] += vol\n            if "зерн" in (g1 + " " + str(r.get("group_level_2") or "")).lower():\n                b["grain_kt"] += vol',
            1,
        )
        s = s.replace(
            '        if max_d: meta["cargoLatestDate"] = max_d',
            '        if max_d: meta["cargoLatestDate"] = max_d\n        out["cargoNomenclature"] = sorted([{"group": k, "kt": round(v, 2)} for k, v in cargo_groups.items()], key=lambda x: x["kt"], reverse=True)[:12]\n        out["teuTotal"] = round(teu_total, 1)',
            1,
        )
        sync_p.write_text(s, encoding="utf-8")
        print("OK: виправлено TEU та Номенклатуру в scripts/sync_script.py")

    # 2. Перевіряємо поточні діагностики в dashboard-data.json
    dj = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))
    print("\n=== 1. Статус джерел у dashboard-data.json ===")
    for src in (dj.get("opsReportingSync") or {}).get("sources") or []:
        print(" ", src)

    # 3. Дивимось всі колонки 1 рядка vessel_incidents та решту логіки VDM
    m = re.search(r"vdmKey:\s*'([^']+)'", (root / "index.html").read_text(encoding="utf-8"))
    vdm_key = m.group(1) if m else ""
    req = Request(f"{VDM_URL}/rest/v1/vessel_incidents?select=*&limit=2", headers={"apikey": vdm_key, "Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        vrows = json.loads(resp.read().decode("utf-8"))
    if vrows:
        print(f"\n=== 2. Усі колонки vessel_incidents ({len(vrows[0])}) ===")
        print(" ", list(vrows[0].keys()))
        print("  Приклад значень (без довгих текстів):", {k: (str(v)[:50] if v is not None else None) for k, v in vrows[0].items()})

    print("\n=== 3. Мапер рядків у VDM loader.js та buildUniqueVessels у dashboard.js ===")
    loader_js = get_text(f"https://raw.githubusercontent.com/{ORG}/VesselDamageMonitor/main/js/data/loader.js")
    for pat in (r"function\s+mapSupabaseRow[\s\S]*?\n\}", r"function\s+normalizeRecord[\s\S]*?\n\}", r"\.from\(['\"]vessel_incidents['\"][\s\S]{0,1200}"):
        mm = re.search(pat, loader_js)
        if mm:
            print(mm.group(0)[:900])

    dash_js = get_text(f"https://raw.githubusercontent.com/{ORG}/VesselDamageMonitor/main/js/features/dashboard/dashboard.js")
    mm2 = re.search(r"function\s+buildUniqueVessels[\s\S]*?\n\}", dash_js)
    if mm2:
        print("\n--- buildUniqueVessels ---\n" + mm2.group(0)[:1000])


if __name__ == "__main__":
    main()