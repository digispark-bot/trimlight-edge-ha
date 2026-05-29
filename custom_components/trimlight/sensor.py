"""Trimlight Edge sensor platform — exposes the current effect with pixel data."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SWITCH_STATE_OFF
from .coordinator import TrimlightCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one current-effect sensor per Trimlight device."""
    coordinator: TrimlightCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        TrimlightCurrentEffectSensor(coordinator, device_id)
        for device_id in coordinator.data
    )


class TrimlightCurrentEffectSensor(
    CoordinatorEntity[TrimlightCoordinator], SensorEntity
):
    """Exposes the device's currently active effect plus its pixel map.

    State: the active effect's name (or ``"off"`` when the device
    switchState is OFF). Attributes carry the structured detail
    (effect_id, category, mode, speed, brightness, pixel_len, reverse,
    pixels) — useful for state-driven automations and for dashboard
    cards like the pixel-grid preview.

    Zero new API calls: the data is already fetched by the coordinator
    in ``get_device`` and merged into ``coordinator.data``; this entity
    just surfaces it.

    The ``pixels`` attribute is excluded from the recorder DB via
    ``_unrecorded_attributes`` — it changes on every poll and has no
    analytical value as a time series.

    The pixel-preview dashboard pattern was first implemented in
    djmattyb206/TrimlightHomeAssistant; the attribute shape is ported
    here under MIT with attribution.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "current_effect"
    _unrecorded_attributes = frozenset({"pixels"})

    def __init__(
        self, coordinator: TrimlightCoordinator, device_id: str
    ) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        self._attr_unique_id = f"{device_id}_current_effect"

    @property
    def _data(self) -> dict[str, Any]:
        """Return the coordinator data for this device."""
        return self.coordinator.data.get(self._device_id, {})

    @property
    def _effect(self) -> dict[str, Any]:
        """Return the currently active effect dict from the device."""
        return self._data.get("currentEffect") or {}

    @property
    def device_info(self) -> DeviceInfo:
        """Bind this sensor to the same HA device as the light entity."""
        return DeviceInfo(identifiers={(DOMAIN, self._device_id)})

    @property
    def available(self) -> bool:
        """Mirror the light entity's availability rule."""
        return self._data.get("connectivity", 0) == 1

    @property
    def native_value(self) -> str | None:
        """Return the active effect's name, or ``'off'`` when switched off."""
        if self._data.get("switchState") == SWITCH_STATE_OFF:
            return "off"
        name = (self._effect.get("name") or "").strip()
        return name or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return structured detail for the active effect."""
        e = self._effect
        return {
            "effect_id": e.get("id"),
            "category": e.get("category"),
            "mode": e.get("mode"),
            "speed": e.get("speed"),
            "brightness": e.get("brightness"),
            "pixel_len": e.get("pixelLen"),
            "reverse": e.get("reverse"),
            "pixels": e.get("pixels"),
        }
