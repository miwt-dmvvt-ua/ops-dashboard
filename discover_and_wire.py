# discover_and_wire.py
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MAIN_URL = "https://bwbbchtyrjuapmgffwnb.supabase.co"
MAIN_KEY = "sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
VDM_REPO = "miwt-dmvvt-ua/VesselDamageMonitor"


def http_get_json(url: str, headers: dict[str, str] | None = None) -> tuple[int, object]:
    req = Request(url, headers=headers or {"User-Agent": "miwt-ops-dashboard", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(body)
        except Exception:
            return exc.code, body
    except Exception as exc:
        return 0, str(exc)


def http_get_text(url: str) -> str:
    req = Request(url, headers={"User-Agent": "miwt-ops-dashboard"})
    try:
        with urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def inspect_vdm_repo() -> dict:
    print(f"1) Читаємо структуру {VDM_REPO} з GitHub...")
    branch = "main"
    code, tree = http_get_json(f"https://api.github.com/repos/{VDM_REPO}/git/trees/main?recursive=1")
    if code != 200 or not isinstance(tree, dict) or "tree" not in tree:
        branch = "master"
        code, tree = http_get_json(f"https://api.github.com/repos/{VDM_REPO}/git/trees/master?recursive=1")

    if code != 200 or not isinstance(tree, dict):
        print(f"   [WARN] GitHub API повернув {code}: {str(tree)[:180]}")
        return {}

    files = [x["path"] for x in tree.get("tree", []) if x.get("type") == "blob"]
    print(f"   Гілка: {branch}, файлів: {len(files)}")

    found_tables: list[str] = []
    found_urls: list[str] = []
    found_keys: list[str] = []
    data_files: list[str] = []

    target_files = [
        f for f in files
        if f.endswith((".sql", ".js", ".ts", ".json"))
        and not f.startswith(("node_modules/", "tests/", "dist/"))
    ]

    for path in target_files:
        raw_url = f"https://raw.githubusercontent.com/{VDM_REPO}/{branch}/{path}"
        if path.endswith(".json") and path not in ("package.json", "package-lock.json", "tsconfig.json"):
            data_files.append(raw_url)
            continue
        txt = http_get_text(raw_url)
        if not txt:
            continue

        # Шукаємо Supabase URL / ключі
        for u in re.findall(r"https://[a-z0-9-]+\.supabase\.co", txt):
            if u not in found_urls:
                found_urls.append(u)
        for k in re.findall(r"(?:sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)", txt):
            if k not in found_keys:
                found_keys.append(k)

        # Шукаємо CREATE TABLE / .from('...') / /rest/v1/...
        for t in re.findall(r"CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+([a-zA-Z0-9_.\"']+)", txt, flags=re.I):
            t_clean = t.strip().strip('"').strip("'")
            if t_clean not in found_tables:
                found_tables.append(t_clean)
        for t in re.findall(r"CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+([a-zA-Z0-9_.\"']+)", txt, flags=re.I):
            t_clean = t.strip().strip('"').strip("'")
            if t_clean not in found_tables:
                found_tables.append(t_clean)
        for t in re.findall(r"\.from\(\s*['\"]([a-zA-Z0-9_.]+)['\"]\s*\)", txt):
            if t not in found_tables:
                found_tables.append(t)
        for t in re.findall(r"/rest/v1/([a-zA-Z0-9_]+)", txt):
            if t not in found_tables:
                found_tables.append(t)

    # Перевіряємо також GitHub Pages VDM (може містити зібраний JS або data.json)
    pages_html = http_get_text("https://miwt-dmvvt-ua.github.io/VesselDamageMonitor/")
    for u in re.findall(r"https://[a-z0-9-]+\.supabase\.co", pages_html):
        if u not in found_urls:
            found_urls.append(u)

    print(f"   Знайдені URL Supabase: {found_urls}")
    print(f"   Знайдені таблиці/в'юхи VDM: {found_tables}")
    print(f"   Знайдені JSON-файли даних: {data_files}")
    return {
        "branch": branch,
        "urls": found_urls,
        "keys": found_keys,
        "tables": found_tables,
        "data_files": data_files,
        "files": files,
    }


def probe_supabase_tables(url: str, key: str, extra_tables: list[str]) -> list[dict]:
    print(f"\n2) Перевіряємо таблиці у {url} ...")
    # Додаткові кандидати для МПРС (17.12) та VDM
    mprs_candidates = [
        ("public", "sar_metrics"), ("public", "sar_kpi_events"),
        ("public", "sar_reports"), ("public", "mprs_reports"), ("public", "mprs_daily"),
        ("ops_hub", "v_sar_metrics"), ("ops_hub", "v_sar_reports"), ("ops_hub", "v_mprs_reports"),
        ("ops_hub", "v_mprs_daily"), ("ops_hub", "v_daily_reports"), ("ops_hub", "v_bulletins"),
        ("ops_hub", "v_ampu_bulletins"), ("ops_hub", "v_ampu_incidents"), ("ops_hub", "v_canal_queues"),
    ]
    vdm_candidates = []
    for t in extra_tables:
        if "." in t:
            s, tb = t.split(".", 1)
            vdm_candidates.append((s, tb))
        else:
            vdm_candidates.extend([("public", t), ("ops_hub", t)])

    for t in ("vessel_incidents", "v_vessel_incidents", "damaged_vessels", "v_damaged_vessels",
              "vessel_damage", "vdm_incidents", "incidents", "v_incidents", "ship_incidents"):
        vdm_candidates.extend([("public", t), ("ops_hub", t)])

    seen = set()
    hits = []
    for schema, tbl in mprs_candidates + vdm_candidates:
        if (schema, tbl) in seen:
            continue
        seen.add((schema, tbl))
        headers = {"apikey": key, "Accept": "application/json", "Range": "0-2", "Range-Unit": "items"}
        if key.count(".") == 2:
            headers["Authorization"] = f"Bearer {key}"
        if schema != "public":
            headers["Accept-Profile"] = schema
        code, body = http_get_json(f"{url.rstrip('/')}/rest/v1/{tbl}?select=*", headers)
        if code in (200, 206) and isinstance(body, list):
            cols = list(body[0].keys()) if body and isinstance(body[0], dict) else []
            print(f"   [OK {code}] {schema}.{tbl} -> рядків у зразку: {len(body)}, колонки: {cols[:10]}")
            hits.append({"schema": schema, "table": tbl, "code": code, "sample": body, "cols": cols})
        elif code in (401, 403):
            print(f"   [RLS/ПРАВА {code}] {schema}.{tbl} -> {str(body)[:120]}")
            hits.append({"schema": schema, "table": tbl, "code": code, "sample": [], "cols": []})
    return hits


def wire_into_project(root: Path, vdm_url: str, vdm_key: str, vdm_schema: str, vdm_table: str, vdm_json_url: str) -> None:
    idx = root / "index.html"
    if idx.exists():
        src = idx.read_text(encoding="utf-8")
        # Вшиваємо знайдені реквізити VDM у UI_DEF (щоб працювало одразу без ручного вводу)
        src = re.sub(r"vdmUrl:\s*'[^']*'", f"vdmUrl: '{vdm_url}'", src, count=1)
        src = re.sub(r"vdmKey:\s*'[^']*'", f"vdmKey: '{vdm_key}'", src, count=1)
        tbl_full = f"{vdm_schema}.{vdm_table}" if (vdm_schema and vdm_table and vdm_schema != "public") else vdm_table
        src = re.sub(r"vdmTable:\s*'[^']*'", f"vdmTable: '{tbl_full}'", src, count=1)
        src = re.sub(r"vdmJsonUrl:\s*'[^']*'", f"vdmJsonUrl: '{vdm_json_url}'", src, count=1)

        # Важливо: якщо в localStorage вже збережені старі порожні vdmTable / vdmUrl, підставляємо знайдені
        override_snippet = (
            f"if (!ui.vdmTable && '{tbl_full}') ui.vdmTable = '{tbl_full}';\n"
            f"if (!ui.vdmJsonUrl && '{vdm_json_url}') ui.vdmJsonUrl = '{vdm_json_url}';\n"
            f"if ('{vdm_url}' && ui.vdmUrl === SUPABASE_CONFIG.url && '{vdm_url}' !== SUPABASE_CONFIG.url) {{ ui.vdmUrl = '{vdm_url}'; ui.vdmKey = '{vdm_key}'; }}"
        )
        if "ui.vdmTable = '" not in src:
            src = src.replace(
                "try { Object.assign(ui, JSON.parse(localStorage.getItem(UI_KEY) || '{}')); } catch (e) {}",
                "try { Object.assign(ui, JSON.parse(localStorage.getItem(UI_KEY) || '{}')); } catch (e) {}\n    " + override_snippet,
                1,
            )
        idx.write_text(src, encoding="utf-8")
        print(f"\n3) Прошито в index.html: url={vdm_url or vdm_json_url}, table={tbl_full or 'auto'}")

    sync_py = root / "scripts" / "sync_script.py"
    if sync_py.exists():
        s = sync_py.read_text(encoding="utf-8")
        if vdm_url and "DEFAULT_VDM_URL" not in s:
            s = s.replace(
                f'DEFAULT_MAIN_ANON_KEY = "{MAIN_KEY}"',
                f'DEFAULT_MAIN_ANON_KEY = "{MAIN_KEY}"\nDEFAULT_VDM_URL = "{vdm_url}"\nDEFAULT_VDM_KEY = "{vdm_key}"\nDEFAULT_VDM_TABLE = "{tbl_full}"\nDEFAULT_VDM_JSON_URL = "{vdm_json_url}"',
                1,
            )
            s = s.replace('os.environ.get("VDM_JSON_URL", "").strip()', 'os.environ.get("VDM_JSON_URL", "").strip() or DEFAULT_VDM_JSON_URL')
            s = s.replace('os.environ.get("VDM_SUPABASE_URL", "").strip() or main_url or DEFAULT_MAIN_SUPABASE_URL', 'os.environ.get("VDM_SUPABASE_URL", "").strip() or DEFAULT_VDM_URL or main_url')
            s = s.replace('os.environ.get("VDM_SUPABASE_ANON_KEY", "").strip()', 'os.environ.get("VDM_SUPABASE_ANON_KEY", "").strip() or DEFAULT_VDM_KEY')
            s = s.replace('os.environ.get("VDM_SUPABASE_TABLE", "").strip()', 'os.environ.get("VDM_SUPABASE_TABLE", "").strip() or DEFAULT_VDM_TABLE')
            sync_py.write_text(s, encoding="utf-8")
            print("   Прошито в scripts/sync_script.py")


def main() -> None:
    root = Path(__file__).resolve().parent
    info = inspect_vdm_repo()
    urls = info.get("urls") or []
    keys = info.get("keys") or []
    tables = info.get("tables") or []
    data_files = info.get("data_files") or []

    vdm_url = urls[0] if urls else MAIN_URL
    vdm_key = keys[0] if keys else MAIN_KEY

    hits_main = probe_supabase_tables(MAIN_URL, os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip() or MAIN_KEY, tables)
    hits_vdm = hits_main if vdm_url == MAIN_URL else probe_supabase_tables(vdm_url, vdm_key, tables)

    # Шукаємо робочу таблицю VDM
    vdm_hit = next(
        (h for h in hits_vdm if h["code"] in (200, 206) and h["table"] not in ("sar_metrics", "sar_kpi_events", "v_ampu_incidents", "v_canal_queues", "convention_vessels")),
        None,
    )
    vdm_schema = vdm_hit["schema"] if vdm_hit else ""
    vdm_table = vdm_hit["table"] if vdm_hit else (tables[0] if tables else "")

    # Якщо знайдено статичний JSON даних у репозиторії VDM
    vdm_json = ""
    for df in data_files:
        if any(w in df.lower() for w in ("incident", "vessel", "damage", "data", "seed")):
            vdm_json = df
            break

    wire_into_project(root, vdm_url, vdm_key, vdm_schema, vdm_table, vdm_json)


if __name__ == "__main__":
    main()