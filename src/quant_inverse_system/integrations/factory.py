from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from quant_inverse_system.integrations.base import RunDeliveryConnector
from quant_inverse_system.integrations.filesystem_drop import FilesystemDropConnector


def describe_delivery_target(target: str) -> Dict[str, Any]:
    value = str(target or "").strip()
    if not value:
        raise ValueError("delivery target must not be empty")
    if value.startswith("file://"):
        path = value[len("file://") :]
        if not path:
            raise ValueError("file:// delivery target must include a filesystem path")
        normalized = str(Path(path).expanduser())
    else:
        normalized = str(Path(value).expanduser())
    return {
        "connector_type": "filesystem_drop",
        "requested_target": value,
        "normalized_target": normalized,
        "implemented": True,
        "status": "ready",
        "message": "Filesystem drop connector is ready.",
    }


def create_delivery_connector(target: str) -> RunDeliveryConnector:
    descriptor = describe_delivery_target(target)
    return FilesystemDropConnector(descriptor["normalized_target"])
