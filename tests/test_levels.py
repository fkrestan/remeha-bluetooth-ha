"""Simple / Tuner / Advanced levels, reset to default selection, new control types,
time programs and the switch / time entities."""

import datetime as dt
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.remeha_bluetooth.catalog import (
    DEFAULT_KEYS,
    TUNER_KEYS,
    decode_time_program_day,
    decode_raw,
)
from custom_components.remeha_bluetooth.client import RemehaData
from custom_components.remeha_bluetooth.const import DOMAIN
from custom_components.remeha_bluetooth.controls import (
    CONTROLS_BY_KEY,
    SIMPLE_CONTROL_KEYS,
    TUNER_CONTROL_KEYS,
    time10_to_time,
)
from custom_components.remeha_bluetooth.coordinator import (
    active_controls,
    active_extras,
    active_time_programs,
)
from custom_components.remeha_bluetooth.menu_controls import MENU_CONTROLS

ADDR = "00:80:E1:11:22:33"
# Live EHC-16 day struct: 06:00 comfort, 22:00 eco (every day, programs 1-3, CH and DHW)
LIVE_DAY = bytes.fromhex("02001024000084000000000000000000000000")


def _entry(options, model="EHC-16"):
    return MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="Heat pump",
                           data={"address": ADDR, "pin": "123456", "model": model},
                           options=options)


# ---- selection per level ----------------------------------------------------
def test_extras_per_level():
    simple = {e.key for e in active_extras(_entry({"mode": "simple"}))}
    tuner = {e.key for e in active_extras(_entry({"mode": "tuner"}))}
    assert simple == set(DEFAULT_KEYS)
    assert simple < tuner
    assert {"dhw_active", "three_way_valve", "season_mode", "blocking_code"} <= tuner
    assert active_time_programs(_entry({"mode": "simple"})) == []
    assert active_time_programs(_entry({"mode": "tuner"})) == ["ch_time_program", "dhw_time_program"]
    # Advanced without a saved pick starts from the Tuner set
    adv = {e.key for e in active_extras(_entry({"mode": "advanced"}))}
    assert adv == tuner
    picked = active_extras(_entry({"mode": "advanced", "extras": ["water_flow"]}))
    assert [e.key for e in picked] == ["water_flow"]


def test_backup_power_hidden_on_ehc16():
    # Live EHC-16 (Confida): HM040 0x4328 -> SDO abort 0x06010000 (no backup boiler)
    pick = {"mode": "advanced", "extras": ["backup_power", "room_temperature"]}
    assert [e.key for e in active_extras(_entry(pick))] == ["room_temperature"]
    assert [e.key for e in active_extras(_entry(pick, model="EHC-07"))] == [
        "backup_power", "room_temperature"]
    # CM030 0x5404:1 without a room sensor answers 0x8000 -> no value, not -3276.8
    assert decode_raw("i16", b"\x00\x80", 10) is None


def test_controls_per_level():
    assert active_controls(_entry({"mode": "tuner"})) == []  # writing off
    simple = [c.key for c in active_controls(_entry({"mode": "simple", "allow_write": True}))]
    tuner = [c.key for c in active_controls(_entry({"mode": "tuner", "allow_write": True}))]
    assert simple == SIMPLE_CONTROL_KEYS
    assert tuner == TUNER_CONTROL_KEYS and set(simple) < set(tuner)
    gen = MENU_CONTROLS[0].key
    adv = _entry({"mode": "advanced", "allow_write": True, "controls": ["set_dhw_mode", gen]})
    assert [c.key for c in active_controls(adv)] == ["set_dhw_mode", gen]
    # generated (device-menu) settings only on the model they were scanned on
    other = _entry({"mode": "advanced", "allow_write": True, "controls": [gen]}, model="EHC-07")
    assert active_controls(other) == []


def test_menu_controls_sane():
    assert len(MENU_CONTROLS) > 100
    keys = {c.key for c in MENU_CONTROLS}
    assert len(keys) == len(MENU_CONTROLS)
    for c in MENU_CONTROLS:
        assert c.generated and c.config
        if c.platform == "number":
            assert c.min <= c.max and c.step > 0
        else:
            assert c.options
    # curated objects are not duplicated in the generated list
    curated = {(c.index, c.sub) for c in CONTROLS_BY_KEY.values()}
    assert not curated & {(c.index, c.sub) for c in MENU_CONTROLS}


# ---- encoding / decoding -----------------------------------------------------
def test_new_control_types_encode():
    assert CONTROLS_BY_KEY["set_bivalent_temperature"].encode(-4) == (-400).to_bytes(2, "little", signed=True)
    assert CONTROLS_BY_KEY["set_dhw_hysteresis"].encode(10) == (1000).to_bytes(2, "little")
    assert CONTROLS_BY_KEY["set_summer_winter_threshold"].encode(22) == bytes.fromhex("9808")  # live
    assert CONTROLS_BY_KEY["set_dhw_enabled"].encode(True) == b"\x01"
    assert CONTROLS_BY_KEY["set_silent_mode"].encode(False) == b"\x00"
    assert CONTROLS_BY_KEY["set_silent_start"].encode(dt.time(22, 0)) == bytes([132])  # live 0x84
    assert CONTROLS_BY_KEY["set_silent_end"].encode(dt.time(6, 0)) == bytes([36])      # live 0x24
    assert CONTROLS_BY_KEY["set_dhw_mode"].encode("scheduling") == b"\x00"
    with pytest.raises(ValueError):
        CONTROLS_BY_KEY["set_silent_start"].encode(dt.time(22, 5))
    with pytest.raises(ValueError):
        CONTROLS_BY_KEY["set_bivalent_temperature"].encode(25)


def test_time_and_code_decoding():
    assert time10_to_time(132) == dt.time(22, 0)
    assert time10_to_time(None) is None and time10_to_time(200) is None
    assert decode_time_program_day(LIVE_DAY) == [("06:00", "comfort"), ("22:00", "eco")]
    assert decode_time_program_day(b"\x07") is None
    assert decode_raw("code", b"\xff") == 255
    # HP000 read live: 70fe -> -4.0 °C
    assert decode_raw("i16", bytes.fromhex("70fe"), 100) == -4.0


# ---- options flow: levels + reset to default selection -----------------------
async def test_options_levels_and_reset(hass):
    entry = _entry({"mode": "advanced", "allow_write": True,
                    "extras": ["water_flow"], "controls": ["set_dhw_mode"]})
    entry.add_to_hass(hass)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["step_id"] == "init"
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {"mode": "advanced", "allow_write": True, "reset_selection": False})
    assert r["step_id"] == "advanced"
    schema = {str(k): k for k in r["data_schema"].schema}
    assert schema["extras"].default() == ["water_flow"]
    assert schema["controls"].default() == ["set_dhw_mode"]

    # reset: the form comes back with the level's defaults; nothing is written
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {"mode": "advanced", "allow_write": True, "reset_selection": True})
    schema = {str(k): k for k in r["data_schema"].schema}
    assert schema["extras"].default() == [k for k in TUNER_KEYS]
    assert schema["controls"].default() == TUNER_CONTROL_KEYS
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {"extras": schema["extras"].default(),
                       "controls": schema["controls"].default()})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["controls"] == TUNER_CONTROL_KEYS


async def test_options_tuner_reset_drops_saved_pick(hass):
    entry = _entry({"mode": "advanced", "extras": ["water_flow"]})
    entry.add_to_hass(hass)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {"mode": "tuner", "allow_write": False, "reset_selection": True})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"mode": "tuner", "allow_write": False}


# ---- HA entities: switch, time, time-program sensor --------------------------
async def test_independent_blocking_contacts(hass):
    from custom_components.remeha_bluetooth.client import RemehaSession

    entry = _entry({"mode": "advanced", "allow_write": False,
                    "extras": ["bl1_contact", "bl2_contact"]}, model="EHC-08")
    entry.add_to_hass(hass)
    client = MagicMock(is_connected=True, disconnect=AsyncMock())
    session = RemehaSession(client)
    session.device_model = "EHC-08"
    replies = {(1, 0x4304, 0): b"\x01", (1, 0x4305, 0): b"\x01"}

    async def fetch(keys):
        return {k: replies[k] for k in keys if k in replies}, {}

    def contacts():
        return [hass.states.get(f"sensor.heat_pump_bl{i}_contact").state for i in (1, 2)]

    with patch.object(session, "_fetch_objects", fetch), patch(
        "custom_components.remeha_bluetooth.coordinator.async_open_session",
        AsyncMock(return_value=(client, session)),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert contacts() == ["closed", "closed"]  # EHC-08 readback
        replies[1, 0x4304, 0] = b"\x00"
        replies[1, 0x4305, 0] = b"\x02"
        await entry.runtime_data.async_refresh()
        assert contacts() == ["open", "off"]
        del replies[1, 0x4304, 0]
        replies[1, 0x4305, 0] = b"\xff"
        await entry.runtime_data.async_refresh()
        assert contacts() == ["unknown", "unknown"]


async def test_heating_demand_and_regulation(hass):
    from custom_components.remeha_bluetooth.client import RemehaSession
    from tests.test_flow_and_sensors import FakeClient

    # De Dietrich Alezio S R32, EHC-08 1.5.0: demand with compressor stopped.
    client = FakeClient({
        (0x300F, 0): b"EHC-08\x00", (0x4308, 0): b"\x00", (0x431E, 0): b"\x01",
        (0x5415, 1): b"\x00", (0x5416, 1): b"\x01", (0x542E, 1): b"\xe6\x00",
        (0x542F, 1): b"\x96\x00", (0x5430, 1): b"\x2e\x00", (0x435C, 0): b"\x2e\x09",
        (0x2358, 0): b"\x00\x00", (0x2359, 0): b"\xc8\x00", (0x3404, 1): b"\x01",
        (0x3419, 1): b"\xd0\x07",
    })
    keys = ["zone_on_off_demand", "zone_modulating_demand", "zone_outdoor_temperature",
            "zone_outdoor_short_average", "zone_outdoor_long_average", "odu_return_temperature",
            "neutral_band_high", "neutral_band_low", "zone_function", "min_zone_flow_setpoint"]
    assert set(keys).isdisjoint(TUNER_KEYS)
    entry = _entry({"mode": "advanced", "allow_write": False,
                    "extras": keys + ["compressor_requested", "compressor_running"]}, model="EHC-08")
    entry.add_to_hass(hass)
    session = RemehaSession(client)
    await session.authenticate()
    ble = MagicMock(is_connected=True, disconnect=AsyncMock())
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=(ble, session))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert not entry.runtime_data.controls and not entry.runtime_data.climate
        def sensor(name):
            return hass.states.get(f"sensor.heat_pump_{name}")

        assert hass.states.get("binary_sensor.heat_pump_zone_on_off_demand").state == "off"
        assert hass.states.get("binary_sensor.heat_pump_zone_modulating_demand").state == "on"
        assert hass.states.get("binary_sensor.heat_pump_compressor_requested").state == "on"
        assert hass.states.get("binary_sensor.heat_pump_compressor_running").state == "off"
        assert sensor("zone_function").state == "direct"
        for name, value in [("zone_outdoor_temperature", 2.3), ("zone_outdoor_short_average", 1.5),
                            ("zone_outdoor_long_average", 0.46), ("outdoor_unit_return_temperature", 23.5),
                            ("minimum_zone_flow_setpoint", 20)]:
            assert float(sensor(name).state) == value
        for side, value in [("high", 0), ("low", 2)]:
            state = sensor(f"neutral_band_{side}_hysteresis")
            assert float(state.state) == value and state.attributes["unit_of_measurement"] == "K"

        client.objects[0x5416, 1] = b"\xff"
        client.objects[0x542E, 1] = b"\x83\xff"
        client.objects[0x435C, 0] = b"\x00\x80"
        await entry.runtime_data.async_refresh()
        assert hass.states.get("binary_sensor.heat_pump_zone_modulating_demand").state == "unknown"
        assert float(sensor("zone_outdoor_temperature").state) == -1.25
        assert sensor("outdoor_unit_return_temperature").state == "unknown"


async def test_read_only_heating_settings(hass):
    from custom_components.remeha_bluetooth.client import RemehaSession

    keys = ["room_influence", "zone_heat_up_speed", "zone_cool_down_speed",
            "max_preheat_time", "zone_control_strategy", "building_inertia"]
    assert set(keys).isdisjoint(TUNER_KEYS)
    entry = _entry({"mode": "advanced", "allow_write": False, "extras": keys}, model="EHC-08")
    entry.add_to_hass(hass)
    client = MagicMock(is_connected=True, disconnect=AsyncMock())
    session = RemehaSession(client)
    session.device_model = "EHC-08"
    # De Dietrich Alezio S R32, EHC-08 1.5.0. CIRCA is zone 1, AP079 is global.
    replies = {
        (1, 0x3417, 1): b"\x07", (1, 0x346A, 1): b"\x03", (1, 0x346B, 1): b"\x00",
        (1, 0x346C, 1): b"\x00\x00", (1, 0x3471, 1): b"\x03", (1, 0x3040, 0): b"\x03",
    }

    async def fetch(objects):
        return {k: replies[k] for k in objects if k in replies}, {}

    def sensor(name):
        return hass.states.get(f"sensor.heat_pump_{name}")

    with patch.object(session, "_fetch_objects", fetch), patch(
        "custom_components.remeha_bluetooth.coordinator.async_open_session",
        AsyncMock(return_value=(client, session)),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert not entry.runtime_data.controls and not entry.runtime_data.climate
        assert sensor("room_influence").state == "7"
        assert sensor("zone_heat_up_speed").state == "normal"
        assert sensor("zone_cool_down_speed").state == "slowest"
        assert sensor("maximum_preheat_time").state == "0"
        assert sensor("maximum_preheat_time").attributes["unit_of_measurement"] == "min"
        assert sensor("zone_control_strategy").state == "outdoor_and_room"
        assert sensor("building_thermal_inertia").state == "3"

        # The speed scales differ by one. A missing reading must not look like zero.
        replies[1, 0x346A, 1] = b"\x00"
        replies[1, 0x346B, 1] = b"\x03"
        replies[1, 0x346C, 1] = b"\xff\xff"
        del replies[1, 0x3040, 0]
        await entry.runtime_data.async_refresh()
        assert sensor("zone_heat_up_speed").state == "extra_slow"
        assert sensor("zone_cool_down_speed").state == "faster"
        assert sensor("maximum_preheat_time").state == "unknown"
        assert sensor("building_thermal_inertia").state == "unknown"


VALUES = {"cop": 4.1, "status_code": 3, "substatus_code": 30,
          "set_dhw_enabled": 1, "set_silent_start": 132, "set_silent_end": 36,
          "set_silent_mode": 0, "set_forced_summer": 0}


async def test_switch_time_and_time_program(hass):
    entry = _entry({"mode": "tuner", "allow_write": True})
    entry.add_to_hass(hass)
    client = MagicMock(); client.disconnect = AsyncMock(); client.is_connected = True
    s = MagicMock(); s.device_model = "EHC-16"
    s.read_all = AsyncMock(return_value=RemehaData(dict(VALUES)))
    s.write = AsyncMock(side_effect=lambda idx, sub, raw: raw)

    async def read(index, sub=0, element=1, timeout=4.0):
        if (index, sub) in ((0x3458, 1), (0x3653, 1)):
            return b"\x00"  # program 1 selected
        return LIVE_DAY
    s.read = AsyncMock(side_effect=read)
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=(client, s))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert hass.states.get("switch.heat_pump_hot_water_ap017").state == "on"
        assert hass.states.get("time.heat_pump_silent_mode_start_hp094").state == "22:00:00"
        prog = hass.states.get("sensor.heat_pump_heating_time_program")
        assert prog.state == "06:00 comfort, 22:00 eco"
        assert prog.attributes["program"] == 1
        assert prog.attributes["sunday"] == "06:00 comfort, 22:00 eco"

        await hass.services.async_call("switch", "turn_off", {
            "entity_id": "switch.heat_pump_hot_water_ap017"}, blocking=True)
        s.write.assert_awaited_with(0x3013, 0, b"\x00")
        await hass.services.async_call("time", "set_value", {
            "entity_id": "time.heat_pump_silent_mode_start_hp094", "time": "21:30:00"},
            blocking=True)
        s.write.assert_awaited_with(0x235E, 0, bytes([129]))


# ---- time-program write ---------------------------------------------------------
def test_encode_time_program_day_roundtrip():
    from custom_components.remeha_bluetooth.catalog import encode_time_program_day
    assert encode_time_program_day([("06:00", "comfort"), ("22:00", "eco")]) == LIVE_DAY
    for bad in ([("22:00", "eco"), ("06:00", "comfort")],          # not ascending
                [("06:05", "comfort")],                             # not 10-minute step
                [("06:00", "party")],                               # unknown type
                [("0%d:00" % i, "eco") for i in range(7)]):         # > 6 slots
        with pytest.raises(ValueError):
            encode_time_program_day(bad)


def test_segmented_write_frame():
    from custom_components.remeha_bluetooth import protocol as P
    pkts = P.build_write_segments(0x3431, 1, LIVE_DAY)
    assert [p[0] for p in pkts] == [0x00, 0xFF] and all(len(p) <= 20 for p in pkts)
    frame = b"".join(p[1:] for p in pkts)
    assert frame[:11].hex() == "0102000000040001343101" and frame[11:30] == LIVE_DAY
    assert int.from_bytes(frame[-2:], "big") == P.crc16_modbus(frame[:-2])
    # reassembles like a device reply would
    asm = P.Reassembler()
    out = [asm.feed(p) for p in pkts]
    assert out[-1] == frame[:-2]
    # short values stay single-packet and identical to build_write
    assert P.build_write_segments(0x3413, 1, b"\xe6\x00") == [P.build_write(0x3413, 1, b"\xe6\x00")]


async def test_session_segmented_write_reads_back():
    from tests.test_controls import WriteGateway
    from custom_components.remeha_bluetooth.client import RemehaSession
    from custom_components.remeha_bluetooth import client as C, protocol as P

    class SegGateway(WriteGateway):
        def __init__(self, store):
            super().__init__(store)
            self._asm = P.Reassembler()

        async def write_gatt_char(self, uuid, data, response=True):
            body = self._asm.feed(bytes(data))
            if body is None:
                return
            frame = bytes([0xFF]) + P.wrap_frame(body)  # hand a whole frame to the parent
            await super().write_gatt_char(uuid, frame, response)

    gw = SegGateway({(0x3431, 1): bytes(len(LIVE_DAY))})
    s = RemehaSession(gw)
    await gw.start_notify(C.RSP, lambda _c, d: s._rsp.put_nowait(bytes(d)))
    assert await s.write(0x3431, 1, LIVE_DAY) == LIVE_DAY
    assert len(gw.writes) == 1


async def test_set_time_program_service(hass):
    entry = _entry({"mode": "tuner", "allow_write": True})
    entry.add_to_hass(hass)
    client = MagicMock(); client.disconnect = AsyncMock(); client.is_connected = True
    s = MagicMock(); s.device_model = "EHC-16"
    s.read_all = AsyncMock(return_value=RemehaData(dict(VALUES)))
    s.read = AsyncMock(side_effect=lambda i, sub=0, *a, **k: b"\x00" if i in (0x3458, 0x3653) else LIVE_DAY)
    s.write = AsyncMock(side_effect=lambda idx, sub, raw: raw)
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=(client, s))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await hass.services.async_call(DOMAIN, "set_time_program", {
            "kind": "hot_water", "program": 2, "days": ["monday", "sunday"],
            "switch_points": [{"time": "06:00", "type": "comfort"}, {"time": "22:00", "type": "eco"}],
        }, blocking=True)
        assert [c.args[:2] for c in s.write.await_args_list] == [(0x3645, 1), (0x3645 + 6, 1)]
        from homeassistant.exceptions import HomeAssistantError
        s.write.reset_mock()
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "set_time_program", {
                "kind": "heating", "program": 1, "days": ["monday"],
                "switch_points": [{"time": "22:00", "type": "eco"}, {"time": "06:00", "type": "comfort"}],
            }, blocking=True)
        s.write.assert_not_awaited()


async def test_set_time_program_needs_allow_write(hass):
    entry = _entry({"mode": "tuner", "allow_write": False})
    entry.add_to_hass(hass)
    client = MagicMock(); client.disconnect = AsyncMock(); client.is_connected = True
    s = MagicMock(); s.device_model = "EHC-16"
    s.read_all = AsyncMock(return_value=RemehaData(dict(VALUES)))
    s.read = AsyncMock(return_value=LIVE_DAY)
    s.write = AsyncMock()
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=(client, s))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        from homeassistant.exceptions import HomeAssistantError
        with pytest.raises(HomeAssistantError, match="not enabled"):
            await hass.services.async_call(DOMAIN, "set_time_program", {
                "kind": "heating", "program": 1, "days": ["monday"],
                "switch_points": [{"time": "06:00", "type": "comfort"}],
            }, blocking=True)
        s.write.assert_not_awaited()
