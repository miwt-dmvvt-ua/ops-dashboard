from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def validate_dashboard_payload(payload: dict[str, Any]) -> list[str]:
    """Validate structural integrity and key counts of dashboard-data.json."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["Payload must be a JSON object."]

    required_keys = [
        "reference_date",
        "ministry",
        "department",
        "sar",
        "operatingPorts",
        "channels",
        "allPortsRegistry",
        "portFacilities",
        "sarUnits",
        "sarKpiDetails",
        "vesselBreakdown",
    ]
    for key in required_keys:
        if key not in payload:
            errors.append(f"Missing required key: {key}")

    sar = payload.get("sar") or {}
    if isinstance(sar, dict):
        on_duty = sar.get("unitsOnDuty", 0)
        total_units = sar.get("unitsTotal", 0)
        if not isinstance(on_duty, int) or not isinstance(total_units, int) or total_units <= 0:
            errors.append("SAR units must be positive integers.")
        elif on_duty > total_units:
            errors.append("SAR unitsOnDuty cannot exceed unitsTotal.")
        if sar.get("safety24h", 0) < 0 or sar.get("safetyYtd", 0) < 0:
            errors.append("SAR counters cannot be negative.")

    ports = payload.get("allPortsRegistry") or []
    if len(ports) != 18:
        errors.append(f"Expected 18 ports in allPortsRegistry, got {len(ports)}.")

    facilities = payload.get("portFacilities") or []
    if len(facilities) != 64:
        errors.append(f"Expected 64 facilities in portFacilities, got {len(facilities)}.")

    return errors


def sync_data(json_path: Path) -> dict[str, Any]:
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    validation_errors = validate_dashboard_payload(raw)
    if validation_errors:
        raise ValueError("Dashboard payload validation failed: " + "; ".join(validation_errors))
    json_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return raw


def _run_edge_case_tests() -> None:
    sample = json.loads(Path("dashboard-data.json").read_text(encoding="utf-8"))
    assert validate_dashboard_payload(sample) == []

    # Edge case 1: unitsOnDuty > unitsTotal
    bad_units = json.loads(json.dumps(sample))
    bad_units["sar"]["unitsOnDuty"] = 25
    assert any("unitsOnDuty" in e for e in validate_dashboard_payload(bad_units))

    # Edge case 2: negative safety counter
    neg_val = json.loads(json.dumps(sample))
    neg_val["sar"]["safety24h"] = -1
    assert any("negative" in e for e in validate_dashboard_payload(neg_val))

    # Edge case 3: non-dict payload
    assert len(validate_dashboard_payload([])) == 1  # type: ignore[arg-type]


if __name__ == "__main__":
    base = Path(__file__).resolve().parent / "dashboard-data.json"
    data = sync_data(base)
    _run_edge_case_tests()
    print(f"OK: validated {len(data['allPortsRegistry'])} ports and {len(data['portFacilities'])} facilities.")
