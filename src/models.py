from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Olt:
    smartolt_id: int
    name: str
    olt_hardware_version: str | None
    ip: str | None
    telnet_port: int | None
    snmp_port: int | None


@dataclass(frozen=True)
class OltCardDetail:
    olt_id: int
    slot: int | None
    type: str | None
    real_type: str | None
    ports: int | None
    software_version: str | None
    status: str | None
    role: str | None
    info_updated: str | None


@dataclass(frozen=True)
class OltPonPortDetail:
    olt_id: int
    board: int | None
    pon_port: str | None
    pon_type: str | None
    admin_status: str | None
    operational_status: str | None
    min_range: str | None
    max_range: str | None
    tx_power: str | None
    onus_count: int | None
    online_onus_count: int | None
    average_signal: float | None


@dataclass(frozen=True)
class OnuSignalCurrent:
    unique_external_id: str
    sn: str | None
    olt_id: int
    board: int
    port: int
    onu: int | None
    zone_id: int | None
    name: str | None
    address: str | None
    contact: str | None
    odb_id: str | None
    signal_1310: str | None
    signal: str | None
    signal_1490: str | None


@dataclass(frozen=True)
class OnuStatusCurrent:
    unique_external_id: str
    sn: str | None
    olt_id: int
    board: int
    port: int
    onu: int | None
    zone_id: str | None
    name: str | None
    address: str | None
    contact: str | None
    odb_id: str | None
    status: str | None
    last_status_change: str | None
