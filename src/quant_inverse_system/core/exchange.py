from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, Iterable, List, Tuple


def _normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def records_to_csv(records: Iterable[Dict[str, Any]], fieldnames: List[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for record in records:
        writer.writerow({key: _normalize_cell(record.get(key)) for key in fieldnames})
    return buffer.getvalue()


def _parse_json_cell(raw: str, default: Any) -> Any:
    if not raw:
        return default
    return json.loads(raw)


def _build_parse_error(
    *,
    code: str,
    row_no: int,
    field: str,
    message: str,
    raw: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "code": code,
        "row_no": row_no,
        "field": field,
        "message": message,
        "raw": dict(raw),
    }


def parse_observation_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    reader = csv.DictReader(io.StringIO(csv_text))
    observations: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    for row_index, row in enumerate(reader, start=2):
        payload: Dict[str, Any] = {
            "proposal_id": "",
            "y_real": None,
            "batch_no": row.get("batch_no") or None,
            "equipment_id": row.get("equipment_id") or None,
            "operator": row.get("operator") or None,
            "fidelity_level": row.get("fidelity_level") or None,
            "experiment_cost": None,
            "duration_seconds": None,
            "tags": [],
            "conditions": {},
            "metadata": {},
        }

        proposal_id = (row.get("proposal_id") or "").strip()
        payload["proposal_id"] = proposal_id
        if not proposal_id:
            errors.append(
                _build_parse_error(
                    code="missing_proposal_id",
                    row_no=row_index,
                    field="proposal_id",
                    message="proposal_id is required",
                    raw=row,
                )
            )

        raw_y_real = row.get("y_real")
        if raw_y_real in {None, ""}:
            errors.append(
                _build_parse_error(
                    code="missing_y_real",
                    row_no=row_index,
                    field="y_real",
                    message="y_real is required",
                    raw=row,
                )
            )
        else:
            try:
                payload["y_real"] = float(raw_y_real)
            except Exception:
                errors.append(
                    _build_parse_error(
                        code="parse_error",
                        row_no=row_index,
                        field="y_real",
                        message="y_real must be numeric",
                        raw=row,
                    )
                )

        raw_experiment_cost = row.get("experiment_cost")
        if raw_experiment_cost not in {None, ""}:
            try:
                payload["experiment_cost"] = float(raw_experiment_cost)
            except Exception:
                errors.append(
                    _build_parse_error(
                        code="parse_error",
                        row_no=row_index,
                        field="experiment_cost",
                        message="experiment_cost must be numeric",
                        raw=row,
                    )
                )

        raw_duration = row.get("duration_seconds")
        if raw_duration not in {None, ""}:
            try:
                payload["duration_seconds"] = float(raw_duration)
            except Exception:
                errors.append(
                    _build_parse_error(
                        code="parse_error",
                        row_no=row_index,
                        field="duration_seconds",
                        message="duration_seconds must be numeric",
                        raw=row,
                    )
                )

        try:
            payload["tags"] = _parse_json_cell(row.get("tags", ""), [])
        except Exception:
            errors.append(
                _build_parse_error(
                    code="parse_error",
                    row_no=row_index,
                    field="tags",
                    message="tags must be valid JSON",
                    raw=row,
                )
            )

        try:
            payload["conditions"] = _parse_json_cell(row.get("conditions", ""), {})
        except Exception:
            errors.append(
                _build_parse_error(
                    code="parse_error",
                    row_no=row_index,
                    field="conditions",
                    message="conditions must be valid JSON",
                    raw=row,
                )
            )

        try:
            payload["metadata"] = _parse_json_cell(row.get("metadata", ""), {})
        except Exception:
            errors.append(
                _build_parse_error(
                    code="parse_error",
                    row_no=row_index,
                    field="metadata",
                    message="metadata must be valid JSON",
                    raw=row,
                )
            )

        observations.append(payload)
    return observations, errors


def csv_to_observations(csv_text: str) -> List[Dict[str, Any]]:
    observations, errors = parse_observation_csv(csv_text)
    if errors:
        raise ValueError("invalid CSV rows: %s" % ", ".join(str(item["row_no"]) for item in errors[:5]))
    return observations
