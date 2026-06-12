from __future__ import annotations

from typing import Any

import requests

from src.models import Olt, OltCardDetail, OltPonPortDetail, OnuSignalCurrent, OnuStatusCurrent


class SmartOltClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        api_key_header: str = "X-Token",
        timeout_seconds: int = 30,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        self.session.headers.update({api_key_header: api_key})

    def get_olts(self) -> list[Olt]:
        url = f"{self.base_url}/api/system/get_olts"
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        if payload.get("response_code") != "success":
            raise RuntimeError(f"SmartOLT devolvio error: {payload}")

        items = payload.get("response", [])
        return [self._to_olt(item) for item in items]

    def get_olt_cards_details(self, olt_id: int) -> list[OltCardDetail]:
        url = f"{self.base_url}/api/system/get_olt_cards_details/{olt_id}"
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        if payload.get("response_code") != "success":
            raise RuntimeError(f"SmartOLT devolvio error en cards details: {payload}")

        items = payload.get("response", [])
        return [self._to_olt_card_detail(olt_id, item) for item in items]

    def get_olt_pon_ports_details(self, olt_id: int) -> list[OltPonPortDetail]:
        url = f"{self.base_url}/api/system/get_olt_pon_ports_details/{olt_id}"
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        if payload.get("response_code") != "success":
            raise RuntimeError(f"SmartOLT devolvio error en pon ports details: {payload}")

        items = payload.get("response", [])
        return [self._to_olt_pon_port_detail(olt_id, item) for item in items]

    def get_onus_statuses(self, olt_id: int, board: int, port: int) -> list[OnuStatusCurrent]:
        url = f"{self.base_url}/api/onu/get_onus_statuses"
        params = {"olt_id": olt_id, "board": board, "port": port}
        response = self.session.get(url, params=params, timeout=self.timeout_seconds)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        if payload.get("response_code") != "success":
            raise RuntimeError(f"SmartOLT devolvio error en onus statuses: {payload}")

        items = payload.get("response", [])
        return [self._to_onu_status_current(item) for item in items]

    def get_onus_signals(self, olt_id: int, board: int, port: int) -> list[OnuSignalCurrent]:
        url = f"{self.base_url}/api/onu/get_onus_signals"
        params = {"olt_id": olt_id, "board": board, "port": port}
        response = self.session.get(url, params=params, timeout=self.timeout_seconds)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        if payload.get("response_code") != "success":
            raise RuntimeError(f"SmartOLT devolvio error en onus signals: {payload}")

        items = payload.get("response", [])
        return [self._to_onu_signal_current(item) for item in items]

    @staticmethod
    def _as_int(value: Any) -> int | None:
        if value in (None, ""):
            return None
        return int(value)

    @staticmethod
    def _as_float(value: Any) -> float | None:
        if value in (None, ""):
            return None
        return float(value)

    @staticmethod
    def _to_olt(item: dict[str, Any]) -> Olt:
        return Olt(
            smartolt_id=int(item["id"]),
            name=str(item.get("name", "")).strip(),
            olt_hardware_version=item.get("olt_hardware_version") or None,
            ip=item.get("ip") or None,
            telnet_port=SmartOltClient._as_int(item.get("telnet_port")),
            snmp_port=SmartOltClient._as_int(item.get("snmp_port")),
        )

    @staticmethod
    def _to_olt_card_detail(olt_id: int, item: dict[str, Any]) -> OltCardDetail:
        return OltCardDetail(
            olt_id=olt_id,
            slot=SmartOltClient._as_int(item.get("slot")),
            type=item.get("type") or None,
            real_type=item.get("real_type") or None,
            ports=SmartOltClient._as_int(item.get("ports")),
            software_version=item.get("software_version") or None,
            status=item.get("status") or None,
            role=item.get("role") or None,
            info_updated=item.get("info_updated") or None,
        )

    @staticmethod
    def _to_olt_pon_port_detail(olt_id: int, item: dict[str, Any]) -> OltPonPortDetail:
        return OltPonPortDetail(
            olt_id=olt_id,
            board=SmartOltClient._as_int(item.get("board")),
            pon_port=str(item.get("pon_port")) if item.get("pon_port") is not None else None,
            pon_type=item.get("pon_type") or None,
            admin_status=item.get("admin_status") or None,
            operational_status=item.get("operational_status") or None,
            min_range=item.get("min_range") or None,
            max_range=item.get("max_range") or None,
            tx_power=item.get("tx_power") or None,
            onus_count=SmartOltClient._as_int(item.get("onus_count")),
            online_onus_count=SmartOltClient._as_int(item.get("online_onus_count")),
            average_signal=SmartOltClient._as_float(item.get("average_signal")),
        )

    @staticmethod
    def _to_onu_status_current(item: dict[str, Any]) -> OnuStatusCurrent:
        return OnuStatusCurrent(
            unique_external_id=str(item.get("unique_external_id", "")).strip(),
            sn=item.get("sn") or None,
            olt_id=int(item["olt_id"]),
            board=int(item["board"]),
            port=int(item["port"]),
            onu=SmartOltClient._as_int(item.get("onu")),
            zone_id=str(item.get("zone_id")) if item.get("zone_id") is not None else None,
            name=item.get("name") or None,
            address=item.get("address") or None,
            contact=item.get("contact") or None,
            odb_id=str(item.get("odb_id")) if item.get("odb_id") is not None else None,
            status=item.get("status") or None,
            last_status_change=item.get("last_status_change") or None,
        )

    @staticmethod
    def _to_onu_signal_current(item: dict[str, Any]) -> OnuSignalCurrent:
        return OnuSignalCurrent(
            unique_external_id=str(item.get("unique_external_id", "")).strip(),
            sn=item.get("sn") or None,
            olt_id=int(item["olt_id"]),
            board=int(item["board"]),
            port=int(item["port"]),
            onu=SmartOltClient._as_int(item.get("onu")),
            zone_id=SmartOltClient._as_int(item.get("zone_id")),
            name=item.get("name") or None,
            address=item.get("address") or None,
            contact=item.get("contact") or None,
            odb_id=str(item.get("odb_id")) if item.get("odb_id") is not None else None,
            signal_1310=item.get("signal_1310") or None,
            signal=item.get("signal") or None,
            signal_1490=item.get("signal_1490") or None,
        )
