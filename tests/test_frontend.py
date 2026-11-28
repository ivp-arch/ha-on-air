"""The bundled card: served by the integration and registered as a dashboard resource."""

import json
from pathlib import Path
import re
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.on_air.const import (
    CONF_CHANNEL_NAMES,
    CONF_CHANNELS,
    CONF_IPTV_EPG_URL,
    CONF_OPEN_EPG_URL,
    CONF_TONIGHT_END,
    CONF_TONIGHT_START,
    DOMAIN,
    SOURCE_URLS,
)
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

PKG = Path(__file__).parent.parent / "custom_components" / "on_air"
FIXTURES = Path(__file__).parent / "fixtures"
VERSION = json.loads((PKG / "manifest.json").read_text())["version"]
CARD_PATH = "/on_air/on-air-card.js"
CARD_URL = f"{CARD_PATH}?v={VERSION}"
LEGACY_URL = "/hacsfiles/ha-on-air-card/on-air-card.js?hacstag=1"


@pytest.fixture(autouse=True)
def mock_guides(aioclient_mock):
    aioclient_mock.get(SOURCE_URLS["open_epg"], content=(FIXTURES / "open_sample.xml").read_bytes())
    aioclient_mock.get(SOURCE_URLS["iptv_epg"], content=(FIXTURES / "iptv_sample.xml").read_bytes())


async def _setup(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        title="On Air",
        options={
            CONF_OPEN_EPG_URL: SOURCE_URLS["open_epg"],
            CONF_IPTV_EPG_URL: SOURCE_URLS["iptv_epg"],
            CONF_CHANNELS: ["rai1"],
            CONF_CHANNEL_NAMES: {"rai1": "Rai 1"},
            CONF_TONIGHT_START: "20:00:00",
            CONF_TONIGHT_END: "00:00:00",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _lovelace(hass, config=None):
    assert await async_setup_component(hass, "lovelace", config or {})
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_get_info()
    return resources


def _items(resources):
    return [{"type": i["type"], "url": i["url"]} for i in resources.async_items()]


async def test_card_file_is_served(hass, hass_client):
    await _setup(hass)
    client = await hass_client()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert 'customElements.get("on-air-card")' in await resp.text()


def test_card_version_matches_manifest():
    js = (PKG / "www" / "on-air-card.js").read_text(encoding="utf-8")
    assert re.search(r'const CARD_VERSION = "([^"]+)";', js).group(1) == VERSION


def test_card_registers_its_element_only_once():
    js = (PKG / "www" / "on-air-card.js").read_text(encoding="utf-8")
    guard = js.index('if (!customElements.get("on-air-card"))')
    assert guard < js.index('customElements.define("on-air-card"')


async def test_resource_created_in_storage_mode(hass):
    resources = await _lovelace(hass)
    await _setup(hass)
    assert _items(resources) == [{"type": "module", "url": CARD_URL}]


async def test_resource_updated_on_new_version_and_never_duplicated(hass):
    resources = await _lovelace(hass)
    await resources.async_create_item({"res_type": "module", "url": f"{CARD_PATH}?v=0.1.9"})
    await resources.async_create_item({"res_type": "module", "url": "/local/other-card.js"})
    entry = await _setup(hass)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _items(resources) == [
        {"type": "module", "url": CARD_URL},
        {"type": "module", "url": "/local/other-card.js"},
    ]


async def test_yaml_resources_fall_back_to_extra_module_url(hass):
    await _lovelace(hass, {"lovelace": {"resource_mode": "yaml", "resources": []}})
    with patch("custom_components.on_air.frontend.add_extra_js_url") as add_url:
        await _setup(hass)
    add_url.assert_called_with(hass, CARD_URL)


async def test_resource_removed_with_the_entry(hass):
    resources = await _lovelace(hass)
    entry = await _setup(hass)
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _items(resources) == []


async def test_separately_installed_card_raises_a_repair_issue(hass):
    resources = await _lovelace(hass)
    await resources.async_create_item({"res_type": "module", "url": LEGACY_URL})
    await _setup(hass)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "legacy_card_resource")
    assert issue is not None
    assert issue.translation_placeholders == {"url": LEGACY_URL}
    assert {"type": "module", "url": LEGACY_URL} in _items(resources)


async def test_no_repair_issue_without_a_separate_card(hass):
    await _lovelace(hass)
    entry = await _setup(hass)
    # Second pass (restart, reload): the card's own resource is not "legacy".
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "legacy_card_resource") is None
