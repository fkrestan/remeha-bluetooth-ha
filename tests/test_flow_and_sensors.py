from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.remeha_bluetooth import protocol as P
from custom_components.remeha_bluetooth.client import RemehaData, RemehaSession
from custom_components.remeha_bluetooth.const import DOMAIN
from custom_components.remeha_bluetooth.pairing import InvalidPin

ADDR = "00:80:E1:11:22:33"


def _info(name: str = "EHC-07_2529100701"):
    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import AdvertisementData
    adv = AdvertisementData(local_name=name, manufacturer_data={17474: b"R"}, service_data={},
                            service_uuids=[], tx_power=None, rssi=-84, platform_data=())
    dev = BLEDevice(ADDR, name, {"path": "/org/bluez/hci0/dev_00_80_E1_11_22_33"})
    return BluetoothServiceInfoBleak(name=name, address=ADDR, rssi=-84,
        manufacturer_data={17474: b"R"}, service_data={}, service_uuids=[], source="local",
        device=dev, advertisement=adv, connectable=True, time=0, tx_power=None)


VALUES = {"cop": 5.26, "outdoor_temperature": 7.19, "energy_consumed_total": 3559,
          "status_code": 3, "substatus_code": 30}


def _session(model: str = "EHC-07"):
    client = MagicMock(); client.disconnect = AsyncMock(); client.is_connected = True
    s = MagicMock()
    s.device_model = model
    s.read_all = AsyncMock(return_value=RemehaData(dict(VALUES)))
    return client, s


async def test_bluetooth_flow_creates_entry(hass):
    with patch("custom_components.remeha_bluetooth.config_flow.async_open_session",
               AsyncMock(return_value=_session("EHC-07"))):
        r = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_BLUETOOTH}, data=_info("EHC-07_2529100701"))
        assert r["type"] is FlowResultType.FORM and r["step_id"] == "pin"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"pin": "12345"})
        assert r["errors"] == {"base": "pin_format"}
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"pin": "123 456"})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["data"] == {"address": ADDR, "pin": "123456", "serial": "2529100701", "model": "EHC-07"}
    assert r["title"] == "Heat pump"


async def test_flow_wrong_pin(hass):
    with patch("custom_components.remeha_bluetooth.config_flow.async_open_session",
               AsyncMock(side_effect=InvalidPin("x"))):
        r = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_BLUETOOTH}, data=_info())
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"pin": "000000"})
    assert r["errors"] == {"base": "invalid_pin"}


async def test_user_flow_no_devices(hass):
    r = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.ABORT and r["reason"] == "no_devices_found"


async def test_setup_creates_sensors(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="EHC-07_2529100701",
                            data={"address": ADDR, "pin": "123456", "model": "EHC-07"})
    entry.add_to_hass(hass)
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=_session("EHC-07"))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    states = {s.entity_id: s.state for s in hass.states.async_all("sensor")}
    assert states["sensor.heat_pump_cop"] == "5.26"
    assert states["sensor.heat_pump_electricity_used_total"] == "3559"
    assert states["sensor.heat_pump_water_pressure"] == "unknown"
    assert states["sensor.heat_pump_status"] == "heating"
    assert states["sensor.heat_pump_sub_status"] == "Normal internal setpoint"


class FakeClient:
    """Plays the gateway: answers handshakes, GetList (0x08), and single reads (0x00)."""
    def __init__(self, objects: dict[tuple[int, int], bytes]):
        self.cbs = {}
        self.objects = objects
        self._asm = P.Reassembler()

    async def start_notify(self, uuid, cb):
        self.cbs[uuid] = cb

    def _n(self, uuid, data: bytes):
        self.cbs[uuid](None, bytearray(data))

    def _send(self, body: bytes):
        for pkt in P.segment_frame(P.wrap_frame(body)):
            self._n(self._rsp_uuid, pkt)

    async def write_gatt_char(self, uuid, data: bytes, response=True):
        from custom_components.remeha_bluetooth import client as C
        self._rsp_uuid = C.RSP
        if uuid == C.PRE_TRIGGER:
            self._n(C.PRE_CHAL, bytes(8))
        elif uuid == C.PRE_RESP:
            self._n(C.PRE_ACK, b"\x01")
        elif data == P.HS_OPEN:
            self._n(C.RSP, bytes.fromhex("ff01020100020103") + bytes(8) + b"\0\0")
        elif data[:8].hex() == "ff01020100020203" or data == P.HS_FINISH:
            self._n(C.RSP, b"\xff\x01")
        else:
            body = self._asm.feed(data)
            if body is None:
                return
            op = body[5]
            if op == P.OP_READ_REQ:
                node, idx, sub = body[7], int.from_bytes(body[8:10], "big"), body[10]
                if (idx, sub) in self.objects:
                    resp = bytes([1, 2, 0, 0, 0, 1, 0, node]) + body[8:11] + self.objects[(idx, sub)]
                else:
                    resp = bytes([1, 2, 0, 0, 0, 2, 0, node]) + body[8:11] + (0x06020000).to_bytes(4, "little")
                self._send(resp)
            elif op == P.OP_GET_LIST_REQ:
                count = body[7]
                entries = bytearray()
                for i in range(count):
                    off = 8 + i * 5
                    node = body[off + 1]
                    idx = int.from_bytes(body[off + 2 : off + 4], "big")
                    sub = body[off + 4]
                    if (idx, sub) in self.objects:
                        val = self.objects[(idx, sub)]
                        entries.extend([1, node, (idx >> 8) & 0xFF, idx & 0xFF, sub, 0,
                                        (len(val) >> 8) & 0xFF, len(val) & 0xFF])
                        entries.extend(val)
                    else:
                        entries.extend([2, node, (idx >> 8) & 0xFF, idx & 0xFF, sub, 0, 0, 4])
                        entries.extend((0x06020000).to_bytes(4, "little"))
                self._send(bytes([1, 2, 0, 0, 0, 9, 0, count]) + bytes(entries))


async def test_session_decodes():
    fc = FakeClient({
        (0x300F, 0): b"EHC-16\x00\x00",
        (0x431F, 0): (3210).to_bytes(2, "little"),
        (0x501E, 0): (-525).to_bytes(2, "little", signed=True),
        (0x500F, 0): b"\x03",
        (0x5011, 0): b"\x1e",
        (0x5016, 0): b"\xff",
        (0x512F, 1): (2305).to_bytes(4, "little"),
        (0x5089, 0): (840).to_bytes(4, "little"),
    })
    s = RemehaSession(fc)
    await s.authenticate()
    d = (await s.read_all()).values
    assert d["cop"] == 3.21 and d["outdoor_temperature"] == -5.25
    assert d["energy_consumed_total"] == 230.5 and d["water_pressure"] is None
    assert d["energy_delivered_total"] == 840 and d["spf"] == 3.64
    assert d["energy_delivered_dhw"] is None
    assert d["status_code"] == 3 and d["substatus_code"] == 30


async def test_session_decodes_extras():
    from custom_components.remeha_bluetooth.catalog import BY_KEY
    fc = FakeClient({
        (0x500C, 0): (400).to_bytes(2, "little"),
        (0x43B5, 0): (9).to_bytes(2, "little"),
        (0x4308, 0): b"\x01",
        (0x530C, 0): (209).to_bytes(4, "little"),
        (0x5404, 1): b"\x00\x80",
        (0x505B, 0): (1242).to_bytes(4, "little"),
    })
    s = RemehaSession(fc)
    await s.authenticate()
    keys = ["electric_power", "pump_speed", "compressor_running", "compressor_hours",
            "room_temperature", "heat_output"]
    d = (await s.read_all([BY_KEY[k] for k in keys])).values
    assert d["electric_power"] == 0.9 and d["pump_speed"] == 40
    assert d["compressor_running"] is True and d["compressor_hours"] == 209
    assert d["room_temperature"] is None and d["heat_output"] == 1.242


async def test_high_resolution_room_temperature():
    from custom_components.remeha_bluetooth.catalog import BY_KEY, TUNER_KEYS

    # Paired CM030 and CM260 readings on De Dietrich EHC-08 1.5.0.
    fc = FakeClient({(0x5404, 1): b"\xd7\x00", (0x5434, 1): b"\x9b\x08"})
    session = RemehaSession(fc)
    await session.authenticate()
    high_res = BY_KEY["room_temperature_high_resolution"]
    assert high_res.key not in TUNER_KEYS and high_res.precision == 2
    sensors = [BY_KEY["room_temperature"], high_res]
    values = (await session.read_all(sensors)).values
    assert values["room_temperature"] == 21.5
    assert values[high_res.key] == 22.03

    fc.objects[0x5434, 1] = b"\x00\x80"
    values = (await session.read_all(sensors)).values
    assert values[high_res.key] is None
    assert values["room_temperature"] == 21.5


async def test_options_simple_and_advanced(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="Heat pump",
                            data={"address": ADDR, "pin": "123456", "model": "EHC-07"})
    entry.add_to_hass(hass)
    values = dict(VALUES, electric_power=0.24, heat_output=1.24,
                  compressor_running=True, compressor_frequency=30)
    client = MagicMock(); client.disconnect = AsyncMock(); client.is_connected = True
    s = MagicMock(); s.device_model = "EHC-07"; s.read_all = AsyncMock(return_value=RemehaData(values))
    with patch("custom_components.remeha_bluetooth.coordinator.async_open_session",
               AsyncMock(return_value=(client, s))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get("sensor.heat_pump_electrical_power").state == "0.24"
        assert hass.states.get("binary_sensor.heat_pump_compressor_running") is None

        r = await hass.config_entries.options.async_init(entry.entry_id)
        assert r["step_id"] == "init"
        r = await hass.config_entries.options.async_configure(r["flow_id"], {"mode": "advanced"})
        assert r["step_id"] == "advanced"
        r = await hass.config_entries.options.async_configure(
            r["flow_id"], {"extras": ["compressor_running", "compressor_frequency"]})
        assert r["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert hass.states.get("binary_sensor.heat_pump_compressor_running").state == "on"
        assert hass.states.get("sensor.heat_pump_compressor_frequency").state == "30"
        assert hass.states.get("sensor.heat_pump_electrical_power") is None

        r = await hass.config_entries.options.async_init(entry.entry_id)
        r = await hass.config_entries.options.async_configure(r["flow_id"], {"mode": "simple"})
        await hass.async_block_till_done()
        assert hass.states.get("sensor.heat_pump_electrical_power").state == "0.24"
        assert hass.states.get("binary_sensor.heat_pump_compressor_running") is None
