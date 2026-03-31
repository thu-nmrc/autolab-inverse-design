from __future__ import annotations

from typing import Any, Dict, Protocol, runtime_checkable


@runtime_checkable
class RunDeliveryConnector(Protocol):
    def describe(self) -> Dict[str, Any]: ...

    def deliver_run_package(
        self,
        *,
        task_id: str,
        run_id: str,
        package_bytes: bytes,
        manifest: Dict[str, Any],
    ) -> Dict[str, Any]: ...

    def fetch_delivery_receipt(
        self,
        *,
        task_id: str,
        run_id: str,
    ) -> Dict[str, Any]: ...
