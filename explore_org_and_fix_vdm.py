# explore_org_and_fix_vdm.py
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ORG = "miwt-dmvvt-ua"
MAIN_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
MAIN_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
VDM_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def get_json(url: str, headers: dict[str, str] | None = None):
    h = {"User-Agent": "miwt-ops-dashboard", "Accept": "application/json"}
    if headers:
        h.update(headers)
    try:
        with urlopen(Request(url, headers=h), timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, str(e)


def get_text(url: str) -> str:
    try:
        with urlopen(Request(url, headers={"User-Agent": "miwt-ops-dashboard"}), timeout=20) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def main() -> None:
    root = Path(__file__).resolve().parent

    print(f"=== 1. Публічні репозиторії GitHub ({ORG}) ===")
    code, repos = get_json(f"https://api.github.com/users/{ORG}/repos?per_page=50")
    if code == 200 and isinstance(repos, list):
        for r in repos:
            print(f" - {r['name']}: {r.get('description') or '—'} | pages={r.get('has_pages')} | updated={r.get('updated_at', '')[:10]}")
    else:
        print(f"   Помилка GitHub API ({code}): {str(repos)[:200]}")

    print("\n=== 2. Аналіз парсингу в VesselDamageMonitor (js/ та app_meta) ===")
    _, tree = get_json(f"https://api.github.com/repos/{ORG}/VesselDamageMonitor/git/trees/main?recursive=1")
    if isinstance(tree, dict) and "tree" in tree:
        js_files = [x["path"] for x in tree["tree"] if x["path"].endswith(".js") and not x["path"].startswith(("tests/", "dist/"))]
        print(f"   JS-файли VDM: {js_files}")
        for jf in js_files:
            txt = get_text(f"https://raw.githubusercontent.com/{ORG}/VesselDamageMonitor/main/{jf}")
            # Шукаємо функції парсингу постраждалих, суден, статусу, флоту
            hits = re.findall(r"(?:function\s+[a-zA-Z0-9_]+|const\s+[a-zA-Z0-9_]+\s*=)[^\n]{0,120}(?:casualt|killed|wounded|missing|vessel|repeat|sunk|status|imo|fleet|danube|ukmto)[^\n]{0,120}", txt, re.I)
            if hits:
                print(f"\n   [{jf}] знайдено логіку ({len(hits)} збігів):")
                for h in hits[:12]:
                    print("     ", h.strip()[:140])

    # Читаємо app_meta та приклади casualties_raw з VDM Supabase
    m = re.search(r"vdmKey:\s*'([^']+)'", (root / "index.html").read_text(encoding="utf-8"))
    vdm_key = m.group(1) if m else MAIN_KEY

    _, meta_rows = get_json(f"{VDM_URL}/rest/v1/app_meta?select=*", {"apikey": vdm_key})
    print(f"\n   [VDM app_meta]: {json.dumps(meta_rows, ensure_ascii=False)[:400]}")

    _, vdm_rows = get_json(f"{VDM_URL}/rest/v1/vessel_incidents?select=seq,year,vessel_raw,location_raw,damage_raw,casualties_raw,measures_raw&limit=300", {"apikey": vdm_key})
    if isinstance(vdm_rows, list):
        cas_samples = [r.get("casualties_raw") for r in vdm_rows if r.get("casualties_raw") and re.search(r"\d", str(r.get("casualties_raw")))]
        print(f"   [VDM casualties_raw з цифрами] усього={len(cas_samples)}, перші 12 прикладів:")
        for cs in cas_samples[:12]:
            print("     -", repr(cs))

    print("\n=== 3. Додаткові колонки у головному Supabase (PortSecurity / Ops-Reporting) ===")
    for schema, tbl in (("public", "seaports"), ("public", "port_facilities"), ("public", "convention_vessels"), ("ops_hub", "v_canal_queues"), ("ops_hub", "v_ampu_incidents")):
        h = {"apikey": MAIN_KEY}
        if schema != "public":
            h["Accept-Profile"] = schema
        st, rows = get_json(f"{MAIN_URL}/rest/v1/{tbl}?select=*&limit=1", h)
        if st == 200 and isinstance(rows, list) and rows:
            print(f"   [{schema}.{tbl}] колонки: {list(rows[0].keys())}")
            if tbl == "v_canal_queues":
                print(f"     summary_notes: {rows[0].get('summary_notes')}")


if __name__ == "__main__":
    main()