"""Optional hot water diagnostics with read-only EHC-08 polling."""

from unittest.mock import AsyncMock, MagicMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.remeha_bluetooth.client import RemehaSession
from custom_components.remeha_bluetooth.const import DOMAIN

# Raw EHC-08 replies to read_object. The operating mode is zone-indexed;
# the counters are scalars and count valve and compressor activity separately.
LIVE = {
    (1, 0x560A, 0): bytes.fromhex("58010000"),
    (1, 0x560B, 0): bytes.fromhex("8b010000"),
    (1, 0x560C, 0): bytes.fromhex("65010000"),
    (1, 0x560D, 0): bytes.fromhex("9e000000"),
    (1, 0x560E, 1): b"\x01",
    (1, 0x560F, 1): b"\x02",
}


async def test_read_only_dhw_diagnostics(hass):
    addr = "00:80:E1:11:22:33"
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=addr, title="Heat pump",
        data={"address": addr, "pin": "123456", "model": "EHC-08"},
        options={"mode": "advanced", "allow_write": False, "extras": [
            "dhw_mode", "dhw_activity", "dhw_valve_cycles", "dhw_valve_hours",
            "dhw_compressor_starts", "dhw_compressor_hours",
        ]},
    )
    entry.add_to_hass(hass)
    client = MagicMock(is_connected=True, disconnect=AsyncMock())
    session = RemehaSession(client)
    session.device_model = "EHC-08"
    replies = LIVE.copy()

    async def fetch(keys):
        return {k: replies[k] for k in keys if k in replies}, {}

    with patch.object(session, "_fetch_objects", fetch), patch(
        "custom_components.remeha_bluetooth.coordinator.async_open_session",
        AsyncMock(return_value=(client, session)),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        def sensor(suffix):
            return hass.states.get(f"sensor.heat_pump_hot_water_{suffix}")

        assert not entry.runtime_data.controls
        assert sensor("operating_mode").state == "manual"
        assert sensor("activity").state == "comfort"
        for key, count in (("valve_cycles", 344), ("valve_hours", 395),
                           ("compressor_starts", 357), ("compressor_hours", 158)):
            state = sensor(key)
            assert int(state.state) == count
            assert state.attributes["state_class"] == "total_increasing"
            if key.endswith("hours"):
                assert state.attributes["unit_of_measurement"] == "h"

        replies[1, 0x560E, 1] = b"\x02"
        replies[1, 0x560C, 0] = b"\xff" * 4
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert sensor("operating_mode").state == "off"
        assert sensor("compressor_starts").state == "unknown"
        assert sensor("valve_cycles").state == "344"
