"""Runs HA against a live coordinator; start one with tests/run_coordinator.sh first."""

import os
from pathlib import Path

import pytest
from homeassistant import config_entries
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from custom_components.shuthost.const import DOMAIN

DATA = os.environ.get("SHUTHOST_TEST_DATA", os.path.expanduser("~/e2e/data"))
pytestmark = pytest.mark.skipif(not os.path.exists(f"{DATA}/ha_client_secret"), reason="no live coordinator")


def discovery() -> HassioServiceInfo:
    secret = Path(DATA, "ha_client_secret").read_text()
    return HassioServiceInfo(
        config={
            "host": "127.0.0.1",
            "port": 8080,
            "ssl": True,
            "client_id": "homeassistant",
            "shared_secret": secret,
        },
        name="ShutHost Coordinator",
        slug="local_shuthost",
        uuid="1234",
    )


async def test_user_flow_bad_secret(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "url": "https://127.0.0.1:8080",
            "client_id": "homeassistant",
            "shared_secret": "nope",
            "verify_ssl": False,
        },
    )
    assert result["errors"] == {"base": "invalid_auth"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"url": "http://127.0.0.1:1", "client_id": "homeassistant", "shared_secret": "nope"},
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_discovery_and_lease(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_HASSIO}, data=discovery()
    )
    assert result["step_id"] == "hassio_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    # A second announcement (add-on restart) must not create a duplicate entry.
    again = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_HASSIO}, data=discovery()
    )
    assert again["reason"] == "already_configured"

    sw = "switch.pc1_lease"
    assert hass.states.get("sensor.pc1_power_state").state in ("online", "offline", "waking", "shutting_down")

    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    assert hass.states.get(sw).state == STATE_ON
    await hass.services.async_call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    assert hass.states.get(sw).state == STATE_OFF
