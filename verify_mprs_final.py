# verify_mprs_final.py
from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    dj = json.loads((root / "dashboard-data.json").read_text(encoding="utf-8"))

    print("1) Підсумковий SAR у dashboard-data.json:")
    print("   reference_date:", dj.get("reference_date"))
    print("   sar:", json.dumps(dj.get("sar"), ensure_ascii=False))
    print("   distress event[0]:", json.dumps(((dj.get("sarKpiDetails") or {}).get("distress") or {}).get("events", [])[:1], ensure_ascii=False))

    reps = dj.get("opsOperationalReports") or []
    inds = dj.get("opsMprsIndicators") or []
    print(f"\n2) Всього operational_reports={len(reps)}, mprs_indicators={len(inds)}")
    if reps:
        print("   Колонки operational_reports:", list(reps[0].keys()))
        # Показуємо 3 останні записи (без довгого raw-тексту)
        for r in reps[-3:]:
            preview = {k: (str(v)[:45] if v is not None else None) for k, v in r.items()}
            print("   rep:", preview)
    if inds:
        print("   Приклад mprs_indicators (останні 6):", inds[-6:])


if __name__ == "__main__":
    main()