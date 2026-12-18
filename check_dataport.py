# check_dataport.py
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DP_URL = "https://ogopbpmxpxjzvzktxder.supabase.co"


def get_json(url: str, headers: dict[str, str] | None = None):
    try:
        with urlopen(Request(url, headers=headers or {"User-Agent": "miwt-ops-dashboard"}), timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:250]
    except Exception as e:
        return 0, str(e)


def main() -> None:
    root = Path(__file__).resolve().parent
    m = re.search(r"vdmKey:\s*'([^']+)'", (root / "index.html").read_text(encoding="utf-8"))
    key = m.group(1) if m else ""

    print("1) Перевіряємо таблиці DataPort у ogopbpmxpxjzvzktxder.supabase.co:")
    for tbl, ord_col in (
        ("dataport_cache_meta", ""),
        ("v_cargo_analytics", "report_date.desc"),
        ("fact_cargo_turnover", "report_date.desc"),
        ("v_port_vessels", "report_date.desc"),
        ("fact_corridors_cargo", "report_date.desc"),
        ("fact_corridors_vessels", "report_date.desc"),
        ("fact_corridors_attacks", "attack_date.desc"),
    ):
        q = f"{DP_URL}/rest/v1/{tbl}?select=*&limit=1" + (f"&order={ord_col}" if ord_col else "")
        code, body = get_json(q, {"apikey": key, "Accept": "application/json"})
        if code == 200 and isinstance(body, list):
            cols = list(body[0].keys()) if body else []
            preview = {k: body[0].get(k) for k in cols[:8]} if body else {}
            print(f"   [OK 200] {tbl}: cols={cols[:12]} | latest={preview}")
        else:
            print(f"   [ERR {code}] {tbl}: {body}")

    print("\n2) Перевіряємо ключ DataPort і RPC у репозиторії miwt-dmvvt-ua/DataPort:")
    _, tree = get_json("https://api.github.com/repos/miwt-dmvvt-ua/DataPort/git/trees/main?recursive=1")
    if isinstance(tree, dict) and "tree" in tree:
        for x in tree["tree"]:
            p = x.get("path", "")
            if p.endswith((".js", ".ts", ".sql")) and "node_modules" not in p:
                with urlopen(Request(f"https://raw.githubusercontent.com/miwt-dmvvt-ua/DataPort/main/{p}", headers={"User-Agent": "miwt-ops-dashboard"}), timeout=15) as r:
                    txt = r.read().decode("utf-8", errors="replace")
                keys = re.findall(r"(?:sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)", txt)
                rpcs = re.findall(r"\.rpc\(\s*['\"]([a-zA-Z0-9_]+)['\"]", txt)
                if keys or rpcs:
                    print(f"   [{p}] keys={keys[:2]} rpcs={rpcs}")


if __name__ == "__main__":
    main()