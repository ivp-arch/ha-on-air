"""The On Air integration: what's on TV now and tonight."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, PLATFORMS
from .coordinator import OnAirCoordinator
from .frontend import (
    async_register_card_path,
    async_remove_card_resource,
    async_setup_card_resource,
)

type OnAirConfigEntry = ConfigEntry[OnAirCoordinator]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the bundled card."""
    await async_register_card_path(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: OnAirConfigEntry) -> bool:
    """Set up On Air from a config entry."""
    # A single entry: the card resource is kept in sync from here.
    await async_setup_card_resource(hass)
    coordinator = OnAirCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: OnAirConfigEntry) -> None:
    """Reload after the options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: OnAirConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: OnAirConfigEntry) -> None:
    """Integration removed: drop the card resource with it."""
    if not hass.config_entries.async_entries(DOMAIN):
        await async_remove_card_resource(hass)
