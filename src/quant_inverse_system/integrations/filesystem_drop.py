from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class FilesystemDropConnector:
    def __init__(self, destination_root: str) -> None:
        self.destination_root = Path(destination_root).expanduser()
        self.destination_root.mkdir(parents=True, exist_ok=True)

    def describe(self) -> Dict[str, Any]:
        return {
            "connector_type": "filesystem_drop",
            "destination_root": str(self.destination_root),
            "implemented": True,
        }

    def deliver_run_package(
        self,
        *,
        task_id: str,
        run_id: str,
        package_bytes: bytes,
        manifest: Dict[str, Any],
    ) -> Dict[str, Any]:
        run_dir = self.destination_root / task_id / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        package_path = run_dir / "run-package.zip"
        manifest_path = run_dir / "delivery-manifest.json"

        package_path.write_bytes(package_bytes)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

        return {
            "connector_type": "filesystem_drop",
            "destination_root": str(self.destination_root),
            "delivery_dir": str(run_dir),
            "package_path": str(package_path),
            "manifest_path": str(manifest_path),
            "package_size_bytes": int(len(package_bytes)),
        }

    def fetch_delivery_receipt(
        self,
        *,
        task_id: str,
        run_id: str,
    ) -> Dict[str, Any]:
        run_dir = self.destination_root / task_id / run_id
        receipt_path = run_dir / "delivery-receipt.json"
        if not receipt_path.exists():
            return {
                "connector_type": "filesystem_drop",
                "available": False,
                "delivery_dir": str(run_dir),
                "receipt_path": str(receipt_path),
            }
        payload = json.loads(receipt_path.read_text(encoding="utf-8"))
        return {
            "connector_type": "filesystem_drop",
            "available": True,
            "delivery_dir": str(run_dir),
            "receipt_path": str(receipt_path),
            "payload": payload,
        }
