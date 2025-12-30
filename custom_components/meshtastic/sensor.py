"""Support for Meshtastic sensors."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .src.config import UPDATE_BEFORE_ADD
from .src.const import DOMAIN
from .src.coordinator import MeshtasticCoordinator


@dataclass(frozen=True, kw_only=True)
class MeshtasticSensorDescription(SensorEntityDescription):
    """Describes Meshtastic sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any]


def _node_info_data(data: dict[str, Any]) -> list[dict[str, Any]]:
    node_info = data.get("node_info")
    if isinstance(node_info, list):
        return node_info
    if isinstance(node_info, dict):
        return [node_info]
    return []


def _last_heard(nodes: list[dict[str, Any]]) -> datetime | None:
    timestamps = [node.get("lastHeard") for node in nodes if node.get("lastHeard")]
    if not timestamps:
        return None
    latest = max(timestamps)
    return dt_util.utc_from_timestamp(latest)


def _primary_node(data: dict[str, Any]) -> dict[str, Any] | None:
    nodes = _node_info_data(data)
    return nodes[0] if nodes else None


def _device_metric(data: dict[str, Any], key: str) -> float | None:
    node = _primary_node(data)
    if not node:
        return None
    metrics = node.get("deviceMetrics", {})
    return metrics.get(key)


SENSOR_DESCRIPTIONS: tuple[MeshtasticSensorDescription, ...] = (
    MeshtasticSensorDescription(
        key="node_count",
        name="Node Count",
        value_fn=lambda data: len(_node_info_data(data)),
    ),
    MeshtasticSensorDescription(
        key="last_heard",
        name="Last Heard",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: _last_heard(_node_info_data(data)),
    ),
    MeshtasticSensorDescription(
        key="battery_level",
        name="Battery Level",
        native_unit_of_measurement="%",
        value_fn=lambda data: _device_metric(data, "batteryLevel"),
    ),
    MeshtasticSensorDescription(
        key="voltage",
        name="Voltage",
        native_unit_of_measurement="V",
        value_fn=lambda data: _device_metric(data, "voltage"),
    ),
)


class MeshtasticSensor(CoordinatorEntity[MeshtasticCoordinator], SensorEntity):
    """Meshtastic sensor."""

    entity_description: MeshtasticSensorDescription

    def __init__(
        self, coordinator: MeshtasticCoordinator, description: MeshtasticSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}-{description.key}"

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Meshtastic sensors based on a config entry."""
    coordinator: MeshtasticCoordinator = hass.data[DOMAIN][config_entry.entry_id][
        "coordinator"
    ]
    async_add_entities(
        [MeshtasticSensor(coordinator, desc) for desc in SENSOR_DESCRIPTIONS],
        update_before_add=UPDATE_BEFORE_ADD,
    )
