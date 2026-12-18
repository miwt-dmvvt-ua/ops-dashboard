# inspect_connected_repos.py
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ORG = "miwt-dmvvt-ua"


def get_json(url: str):
    try:
        with urlopen(Request(url, headers={"User-Agent": "miwt-ops-dashboard", "Accept": "application/json"}), timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def get_text(url: str) -> str:
    try:
        with urlopen(Request(url, headers={"User-Agent": "miwt-ops-dashboard"}), timeout=20) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def patch_ampu_summary_notes(root: Path) -> None:
    p = root / "index.html"
    src = p.read_text(encoding="utf-8")
    old = """      setText('ampu-summary',
        'Портів: ' + state.operatingPorts.length +
        (limited.length ? (' · Обмеження: ' + limited.map(function (p) { return p.name.replace(/МТП\\s*/g, ''); }).join(', ')) : ' · Усі штатно') +
        ' · Каналів відкрито ' + openCh + '/' + canals.length
      );"""
    new = """      var qNote = (state.canalQueues || []).map(function (q) { return q.summary_notes; }).find(Boolean) || '';
      setText('ampu-summary',
        qNote ? qNote : (
          'Портів: ' + state.operatingPorts.length +
          (limited.length ? (' · Обмеження: ' + limited.map(function (p) { return p.name.replace(/МТП\\s*/g, ''); }).join(', ')) : ' · Усі штатно') +
          ' · Каналів відкрито ' + openCh + '/' + canals.length
        )
      );"""
    if old in src:
        src = src.replace(old, new, 1)
        p.write_text(src, encoding="utf-8")
        print("OK: панель ДП «АМПУ» тепер показує живий бюлетень (summary_notes).")


def main() -> None:
    root = Path(__file__).resolve().parent
    patch_ampu_summary_notes(root)

    print("\n=== 1. Точний код парсингу з VesselDamageMonitor/js/core/domain.js ===")
    domain_js = get_text(f"https://raw.githubusercontent.com/{ORG}/VesselDamageMonitor/main/js/core/domain.js")
    if domain_js:
        # Виводимо весь domain.js (або ключові функції) компактно
        for fn in ("parseVesselIdentifiers", "parseCasualties", "detectCurrentStatus", "classifyFleetCategory", "detectImoSeverity", "normalizeVesselKey"):
            m = re.search(rf"export\s+function\s+{fn}\b[\s\S]*?\n\}}", domain_js)
            if not m:
                m = re.search(rf"function\s+{fn}\b[\s\S]*?\n\}}", domain_js)
            if m:
                print(f"\n--- {fn} ---\n{m.group(0)}")

    print("\n=== 2. Схеми / таблиці / джерела в інших репозиторіях ===")
    for repo in ("Ops-Reporting", "DataPort", "NeedsList", "DMVVTUnifiedCommandCenter", "PortSecurity"):
        code, tree = get_json(f"https://api.github.com/repos/{ORG}/{repo}/git/trees/main?recursive=1")
        if code != 200 or not isinstance(tree, dict):
            code, tree = get_json(f"https://api.github.com/repos/{ORG}/{repo}/git/trees/master?recursive=1")
        if code != 200 or not isinstance(tree, dict):
            print(f" - {repo}: недоступно ({code})")
            continue
        files = [x["path"] for x in tree.get("tree", []) if x.get("type") == "blob"]
        sql_or_cfg = [f for f in files if f.endswith((".sql", ".py", ".json")) and not f.startswith(("node_modules/", "dist/"))]
        urls, tables = set(), set()
        for f in files:
            if not f.endswith((".sql", ".js", ".ts", ".py", ".html")):
                continue
            if f.startswith(("node_modules/", "dist/", "tests/")):
                continue
            txt = get_text(f"https://raw.githubusercontent.com/{ORG}/{repo}/main/{f}") or get_text(f"https://raw.githubusercontent.com/{ORG}/{repo}/master/{f}")
            for u in re.findall(r"https://[a-z0-9-]+\.supabase\.co", txt):
                urls.add(u)
            for t in re.findall(r"(?:CREATE\s+(?:TABLE|VIEW)(?:\s+IF\s+NOT\s+EXISTS)?\s+|from\(\s*['\"])([a-zA-Z0-9_.]+)", txt, re.I):
                tables.add(t.strip().strip("'\""))
        print(f" - {repo}: файлів={len(files)}, Supabase={sorted(urls)}, Таблиці/В'юхи={sorted(tables)[:20]}")
        if sql_or_cfg:
            print(f"   ключові файли: {sql_or_cfg[:12]}")


if __name__ == "__main__":
    main()