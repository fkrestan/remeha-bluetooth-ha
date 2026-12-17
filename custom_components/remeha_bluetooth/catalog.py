"""Optional datapoints the user can switch on (Advanced mode).

No Home Assistant imports: also used by tools/try_client.py.
Uses CANopen object indices with per-model fallbacks so values decode
across Confida (EHC-16) and Elga Ace (EHC-07/12/15) controllers.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .protocol import uint32
from .status import (
    ANTI_LEGIONELLA_FREQUENCY,
    ANTI_LEGIONELLA_STATUS,
    CONTACT_POSITION,
    DAY_OF_WEEK,
    HEATING_MODE,
    SEASON_MODE,
    THREE_WAY_VALVE,
    ZONE_ACTIVITY,
    ZONE_CONTROL_STRATEGY,
    ZONE_COOL_DOWN_SPEED,
    ZONE_FUNCTION,
    ZONE_HEAT_UP_SPEED,
    ZONE_MODE,
)

MONITOR_BLOCK = 0x501D


@dataclass(frozen=True)
class Extra:
    key: str
    name: str          # English entity name
    name_nl: str       # Dutch entity name
    code: str          # Remeha parameter code shown in the app ("" if none)
    index: int         # CANopen object index
    sub: int = 0
    vtype: str = "i16"  # i16 | u16 | i8 | u8 | u32 | i32 | bool | yesno | enum | time10 | tod
    scale: float = 1
    unit: str | None = None
    device_class: str | None = None
    state_class: str | None = "measurement"
    precision: int | None = None
    diagnostic: bool = False
    binary: bool = False
    default: bool = False  # also shown in Simple mode
    fallback: tuple[int, int, str, float] | None = None
    enum_map: dict[int, str] | None = None
    unsupported_models: frozenset[str] = frozenset()


_NO_EHC07 = frozenset({"EHC-07"})
# Confida (EHC-16) has no backup boiler: HM040 0x4328 aborts with 0x06010000.
_NO_EHC16 = frozenset({"EHC-16"})


def _t(key, name, nl, code, index, sub=0, scale=100, precision=1, **kw) -> Extra:
    return Extra(key, name, nl, code, index, sub, "i16", scale, "°C", "temperature",
                 precision=precision, **kw)


def _count(key, name, nl, code, index, sub=0, scale=1, unit=None, dc=None, **kw) -> Extra:
    return Extra(key, name, nl, code, index, sub, "u32", scale, unit, dc,
                 "total_increasing", precision=0 if scale == 1 else 1, **kw)


def _flag(key, name, nl, code, index, sub=0, dc=None, **kw) -> Extra:
    return Extra(key, name, nl, code, index, sub, "bool", device_class=dc,
                 state_class=None, binary=True, **kw)


def _enum(key, name, nl, code, index, sub, enum_map, **kw) -> Extra:
    return Extra(key, name, nl, code, index, sub, "enum", 1, None, "enum",
                 None, enum_map=enum_map, **kw)


EXTRAS: tuple[Extra, ...] = (
    # --- legionella (read only, Simple level for every model) ---
    # Verified live on EHC-16 (Confida); not yet checked on EHC-07 (Elga Ace).
    _enum("legionella_frequency", "Anti-legionella schedule", "Anti-legionella frequentie", "DP004",
          0x3604, 0, ANTI_LEGIONELLA_FREQUENCY, default=True),
    _enum("legionella_status", "Anti-legionella status", "Anti-legionella status", "DM061",
          0x561E, 1, ANTI_LEGIONELLA_STATUS, default=True),
    Extra("legionella_last_run", "Last anti-legionella run", "Laatste anti-legionella",
          "DM070", 0x561F, 1, "tod", 1, None, "timestamp", None, default=True),
    _flag("legionella_enabled", "Anti-legionella enabled", "Anti-legionella ingeschakeld",
          "", 0x502E, 4, default=True),
    Extra("legionella_setpoint", "Anti-legionella setpoint", "Setpunt anti-legionella",
          "DP160", 0x365D, 1, "u16", 100, "°C", "temperature", precision=0,
          diagnostic=True, default=True),
    _enum("legionella_start_day", "Anti-legionella start day", "Startdag anti-legionella",
          "DP430", 0x3686, 1, DAY_OF_WEEK, diagnostic=True, default=True),
    Extra("legionella_start_time", "Anti-legionella start time", "Starttijd anti-legionella",
          "DP440", 0x3687, 1, "time10", 1, None, None, None, diagnostic=True, default=True),
    Extra("legionella_duration", "Anti-legionella duration", "Duur anti-legionella", "DP410",
          0x3680, 1, "u16", 1, "min", "duration", None, precision=0, diagnostic=True,
          default=True),
    # DM009 reports the effective mode, independent of the selected weekly program
    # and of the optional writable DP200 control. Mode 2 is Off for DHW.
    _enum("dhw_mode", "Hot water operating mode", "Bedrijfsmodus warm water", "DM009",
          0x560E, 1, {**ZONE_MODE, 2: "off"}),
    _enum("dhw_activity", "Hot water activity", "Activiteit warm water", "DM019",
          0x560F, 1, ZONE_ACTIVITY),
    # --- power ---
    Extra("electric_power", "Electrical power", "Elektrisch vermogen", "HM161",
          0x43B5, 0, "u16", 10, "kW", "power", precision=2, default=True),
    Extra("heat_output", "Heat output", "Warmte-afgifte", "AM047 / HM160",
          0x43B4, 0, "u16", 10, "kW", "power", precision=2, default=True,
          fallback=(0x505B, 0, "u32", 1000)),
    Extra("compressor_frequency", "Compressor frequency", "Compressorfrequentie", "",
          0x4353, 0, "u8", 1, "Hz", "frequency", precision=0),
    Extra("compressor_current", "Compressor current", "Stroom compressor", "HM062",
          0x4340, 0, "u16", 10, "A", "current", precision=1),
    Extra("odu_modulation", "Outdoor unit modulation", "Modulatie buitenunit", "",
          0x434B, 0, "u8", 1, None, None, precision=0),
    Extra("backup_power", "Backup boiler output power", "Vermogen bijverwarming", "HM040",
          0x4328, 0, "u8", 1, "%", None, precision=0, unsupported_models=_NO_EHC16),
    Extra("supply_voltage", "Outdoor unit supply voltage", "Voedingsspanning buitenunit",
          "HM096", 0x4379, 0, "u16", 1, "V", "voltage", precision=0, diagnostic=True,
          unsupported_models=_NO_EHC07),
    # --- water side ---
    Extra("water_flow", "Water flow", "Waterdebiet", "AM056",
          0x5083, 0, "u16", 100, "L/min", "volume_flow_rate", precision=1),
    Extra("odu_water_flow", "Outdoor unit water flow", "Waterdebiet buitenunit", "HM110",
          0x4385, 0, "u16", 100, "L/min", "volume_flow_rate", precision=1,
          unsupported_models=_NO_EHC07),
    Extra("pump_speed", "Pump speed", "Pomptoerental", "AM010",
          0x500C, 0, "u16", 10, "%", None, precision=0),
    Extra("odu_pump_modulation", "Outdoor unit pump modulation", "Modulatie pomp buitenunit",
          "HM123", 0x439B, 0, "u16", 10, "%", None, precision=0,
          unsupported_models=_NO_EHC07),
    # --- temperatures ---
    _t("hp_flow_setpoint", "Heat pump flow setpoint", "Setpunt aanvoer warmtepomp", "HM003",
       0x4303, 0),
    _t("hp_return_temperature", "Heat pump return temperature", "Retourtemperatuur warmtepomp",
       "HM002", 0x4302, 0),
    _t("average_flow_temperature", "Average flow temperature", "Gemiddelde aanvoertemperatuur",
       "HM020", 0x4314, 0),
    _t("control_temperature", "Control temperature", "Regeltemperatuur", "AM040",
       0x5031, 0),
    _t("odu_flow_temperature", "Outdoor unit flow temperature", "Aanvoertemperatuur buitenunit",
       "HM185", 0x435B, 0, unsupported_models=_NO_EHC07),
    _t("odu_return_temperature", "Outdoor unit return temperature", "Retourtemperatuur buitenunit",
       "HM186", 0x435C, 0),
    _t("odu_air_temperature", "Outdoor unit air temperature", "Luchttemperatuur buitenunit",
       "HM098", 0x4377, 0, unsupported_models=_NO_EHC07),
    _t("condenser_temperature", "Condenser temperature", "Condensortemperatuur", "",
       0x434D, 0),
    _t("evaporator_temperature", "Evaporator temperature", "Verdampertemperatuur", "",
       0x434E, 0),
    _t("suction_temperature", "Compressor suction temperature", "Zuiggastemperatuur compressor",
       "", 0x434F, 0),
    _t("discharge_temperature", "Compressor discharge temperature", "Persgastemperatuur compressor",
       "", 0x4350, 0),
    _t("inverter_temperature", "Inverter temperature", "Invertertemperatuur", "HM094",
       0x4380, 0, diagnostic=True, unsupported_models=_NO_EHC07),
    Extra("zone_flow_setpoint", "Zone flow setpoint", "Setpunt aanvoer zone", "CM070",
          0x5408, 1, "u16", 100, "°C", "temperature", precision=1),
    _t("zone_outdoor_temperature", "Zone outdoor temperature", "Buitentemperatuur zone",
       "CM210", 0x542E, 1, precision=2),
    _t("zone_outdoor_short_average", "Zone outdoor short average", "Kort gemiddelde buitentemperatuur zone",
       "CM220", 0x542F, 1, precision=2),
    _t("zone_outdoor_long_average", "Zone outdoor long average", "Lang gemiddelde buitentemperatuur zone",
       "CM230", 0x5430, 1, precision=2),
    _t("room_temperature", "Room temperature", "Kamertemperatuur", "CM030", 0x5404, 1, 10),
    _t("room_temperature_high_resolution", "High-resolution room temperature",
       "Kamertemperatuur met hoge resolutie", "CM260", 0x5434, 1, precision=2),
    _t("room_setpoint", "Room setpoint", "Gewenste kamertemperatuur", "CM190", 0x5419, 1, 10),
    _t("calculated_room_setpoint", "Calculated room setpoint", "Berekende kamertemperatuur",
       "CM280", 0x5436, 1),
    # --- other ---
    Extra("cop_threshold", "Hybrid COP threshold", "COP-drempel hybride", "HM032",
          0x4320, 0, "u16", 1000, None, None, precision=2),
    Extra("fan_speed", "Outdoor fan speed", "Ventilatortoerental buitenunit", "",
          0x4354, 0, "u16", 1, "rpm", None, precision=0),
    Extra("eev_opening", "Expansion valve opening", "Opening expansieventiel", "",
          0x4355, 0, "u16", 1, None, None, precision=0, diagnostic=True),
    Extra("seasonal_efficiency", "Seasonal efficiency", "Seizoensrendement", "AC013 / AC083",
          0x5147, 1, "u16", 100, None, None, precision=2,
          fallback=(0x508A, 0, "u8", 10)),
    # --- modes ---
    _enum("bl1_contact", "BL1 contact", "Contactpositie BL1", "HM004",
          0x4304, 0, CONTACT_POSITION, diagnostic=True),
    _enum("bl2_contact", "BL2 contact", "Contactpositie BL2", "HM005",
          0x4305, 0, CONTACT_POSITION, diagnostic=True),
    _enum("three_way_valve", "3-way valve", "Driewegklep", "AM037",
          0x5028, 0, THREE_WAY_VALVE),
    _enum("season_mode", "Season mode", "Seizoensmodus", "AM091",
          0x50A7, 0, SEASON_MODE),
    _enum("odu_operating_mode", "Outdoor unit operating mode", "Bedrijfsmodus buitenunit", "",
          0x434A, 0, HEATING_MODE),
    _enum("zone_mode", "Zone mode", "Zonemodus", "CM120",
          0x5410, 1, ZONE_MODE),
    _enum("zone_activity", "Zone activity", "Zone-activiteit", "CM130",
          0x5413, 1, ZONE_ACTIVITY),
    _enum("zone_heating_mode", "Zone heating mode", "Verwarmingsmodus zone", "CM200",
          0x541D, 1, HEATING_MODE),
    # --- energy ---
    _count("energy_consumed_cooling", "Electricity used cooling", "Stroomverbruik koelen",
           "AC007 / AC093", 0x512E, 1, 10, "kWh", "energy",
           fallback=(0x5046, 0, "u32", 1)),
    _count("energy_delivered_cooling", "Cooling delivered", "Koeling geleverd", "AC010",
           0x5087, 0, 1, "kWh", "energy"),
    _count("energy_consumed_backup", "Backup energy used", "Energieverbruik bijverwarming",
           "AC018", 0x5065, 0, 1, "kWh", "energy"),
    _count("energy_delivered_backup", "Backup heat delivered", "Warmte geleverd bijverwarming",
           "AC019", 0x507A, 0, 1, "kWh", "energy"),
    _count("energy_consumed_standby", "Standby electricity used", "Stand-by stroomverbruik",
           "AC032", 0x50DA, 0, 1, "kWh", "energy", diagnostic=True),
    # --- counters ---
    # EHC-08: a valve cycle can span multiple compressor starts (e.g. defrost)
    # or none when switching from space heating with the compressor running.
    _count("dhw_valve_cycles", "Hot water valve cycles", "Schakelingen driewegklep warm water",
           "DC002", 0x560A),
    _count("dhw_valve_hours", "Hot water valve hours", "Uren driewegklep warm water",
           "DC003", 0x560B, unit="h", dc="duration"),
    _count("dhw_compressor_starts", "Hot water compressor starts", "Compressorstarts warm water",
           "DC004", 0x560C),
    _count("dhw_compressor_hours", "Hot water compressor hours", "Draaiuren compressor warm water",
           "DC005", 0x560D, unit="h", dc="duration"),
    _count("compressor_hours", "Compressor hours", "Draaiuren compressor", "PC003",
           0x530C, unit="h", dc="duration"),
    _count("compressor_starts", "Compressor starts", "Starts compressor", "PC002", 0x530B),
    _count("heating_hours", "Heating hours", "Uren verwarmen", "PC000",
           0x5300, unit="h", dc="duration"),
    _count("cooling_hours", "Cooling hours", "Uren koelen", "PC005",
           0x530F, unit="h", dc="duration"),
    _count("power_on_hours", "Power-on hours", "Uren aan", "AC001", 0x5000, unit="h", dc="duration",
           diagnostic=True),
    _count("pump_hours", "Pump hours", "Draaiuren pomp", "AC026", 0x50AD, unit="h", dc="duration",
           diagnostic=True),
    _count("pump_starts", "Pump starts", "Starts pomp", "AC027", 0x50AE, diagnostic=True),
    _count("backup_heater_hours", "Backup hours", "Uren bijverwarming", "AC028",
           0x50AF, unit="h", dc="duration"),
    _count("backup_heater_starts", "Backup starts", "Starts bijverwarming", "AC030",
           0x50B1),
    _count("defrost_cycles", "Defrost cycles", "Aantal ontdooicycli", "HC011", 0x43C2,
           unsupported_models=_NO_EHC07),
    _count("defrost_duration", "Defrost duration", "Ontdooiduur", "HC010", 0x43C1,
           unit="min", dc="duration", diagnostic=True, unsupported_models=_NO_EHC07),
    # --- settings (read only) ---
    _enum("zone_function", "Zone function", "Groepsfunctie", "CP020",
          0x3404, 1, ZONE_FUNCTION, diagnostic=True),
    Extra("min_zone_flow_setpoint", "Minimum zone flow setpoint", "Minimaal aanvoersetpunt zone",
          "CP260", 0x3419, 1, "u16", 100, "°C", "temperature", precision=1, diagnostic=True),
    Extra("neutral_band_high", "Neutral band high hysteresis", "Hysterese neutrale band hoog",
          "HP088", 0x2358, 0, "u16", 100, "K", None, None, precision=2, diagnostic=True),
    Extra("neutral_band_low", "Neutral band low hysteresis", "Hysterese neutrale band laag",
          "HP089", 0x2359, 0, "u16", 100, "K", None, None, precision=2, diagnostic=True),
    Extra("heating_curve_slope", "Heating curve slope", "Stooklijn helling", "CP230",
          0x3416, 1, "u8", 10, None, None, precision=1, diagnostic=True),
    Extra("heating_curve_base", "Heating curve base point", "Stooklijn voetpunt", "CP210",
          0x3414, 1, "u16", 10, "°C", "temperature", precision=1, diagnostic=True),
    Extra("room_influence", "Room influence", "Ruimte-invloed", "CP240",
          0x3417, 1, "u8", precision=0, diagnostic=True),
    _enum("zone_heat_up_speed", "Zone heat-up speed", "Opwarmsnelheid zone", "CP730",
          0x346A, 1, ZONE_HEAT_UP_SPEED, diagnostic=True),
    _enum("zone_cool_down_speed", "Zone cool-down speed", "Afkoelsnelheid zone", "CP740",
          0x346B, 1, ZONE_COOL_DOWN_SPEED, diagnostic=True),
    Extra("max_preheat_time", "Maximum preheat time", "Maximale aanwarmtijd", "CP750",
          0x346C, 1, "u16", 1, "min", "duration", None, precision=0, diagnostic=True),
    _enum("zone_control_strategy", "Zone control strategy", "Regelstrategie zone", "CP780",
          0x3471, 1, ZONE_CONTROL_STRATEGY, diagnostic=True),
    Extra("building_inertia", "Building thermal inertia", "Thermische traagheid gebouw", "AP079",
          0x3040, 0, "u8", precision=0, diagnostic=True),
    Extra("max_flow_temperature", "Maximum flow temperature", "Maximale aanvoertemperatuur",
          "CP000", 0x3401, 1, "u16", 100, "°C", "temperature", precision=1, diagnostic=True),
    Extra("low_pressure_warning", "Low water pressure warning", "Waarschuwing lage waterdruk",
          "AP058", 0x302B, 0, "u8", 10, "bar", "pressure", precision=1, diagnostic=True),
    # --- on/off ---
    Extra("zone_on_off_demand", "Zone on/off demand", "Aan/uit-warmtevraag zone", "CM150",
          0x5415, 1, "yesno", state_class=None, binary=True),
    Extra("zone_modulating_demand", "Zone modulating demand", "Modulerende warmtevraag zone", "CM160",
          0x5416, 1, "yesno", state_class=None, binary=True),
    _flag("compressor_running", "Compressor running", "Compressor aan", "HM008", 0x4308,
          dc="running"),
    _flag("compressor_requested", "Compressor requested", "Compressor gevraagd", "HM030", 0x431E),
    _flag("pump_running", "Pump running", "Pomp aan", "AM015", 0x5012, dc="running"),
    _flag("defrosting", "Defrosting", "Ontdooien", "HM009", 0x4309, dc="running"),
    _flag("backup_1_active", "Backup stage 1 active", "Bijverwarming trap 1 aan", "HM012",
          0x430C, dc="running"),
    _flag("backup_2_active", "Backup stage 2 active", "Bijverwarming trap 2 aan", "HM013",
          0x430D, dc="running"),
    _flag("heat_pump_error", "Heat pump error", "Storing warmtepomp", "HM007", 0x4307,
          dc="problem"),
    _flag("frost_protection", "Frost protection", "Vorstbeveiliging", "", 0x502E, 1),
    _flag("heating_enabled", "Heating enabled", "Verwarmen ingeschakeld", "", 0x502E, 7),
    # --- status / errors (Tuner) ---
    _flag("dhw_active", "Hot water production active", "Warmwaterproductie actief", "AM001",
          0x5001, 0, dc="running"),
    Extra("blocking_code", "Blocking code", "Blokkeringscode", "AM004",
          0x5004, 0, "code", 1, None, None, None, precision=0, diagnostic=True),
    Extra("locking_code", "Locking code", "Vergrendelingscode", "AM005",
          0x5005, 0, "code", 1, None, None, None, precision=0, diagnostic=True),
    Extra("warning_code", "Warning code", "Waarschuwingscode", "",
          0x5006, 0, "code", 1, None, None, None, precision=0, diagnostic=True),
)

BY_KEY = {e.key: e for e in EXTRAS}
DEFAULT_KEYS = [e.key for e in EXTRAS if e.default]

LEGIONELLA_KEYS = tuple(e.key for e in EXTRAS if e.key.startswith("legionella_"))
# Computed binary sensor: needs both of these values
LEGIONELLA_OVERDUE_KEY = "legionella_overdue"
LEGIONELLA_OVERDUE_DAYS = {"weekly": 8, "daily": 2}


def legionella_overdue(frequency: str | None, last_run: dt.datetime | None,
                       now: dt.datetime) -> bool | None:
    """True when the last successful run is longer ago than the schedule allows.

    None when the schedule is off / external or unknown (nothing to check).
    A schedule that never completed a run counts as overdue.
    """
    days = LEGIONELLA_OVERDUE_DAYS.get(frequency or "")
    if days is None:
        return None
    if last_run is None:
        return True
    return now - last_run > dt.timedelta(days=days)


# Read for the thermostat (climate entity), on top of the chosen datapoints
CLIMATE_KEYS = ("room_temperature", "room_setpoint", "zone_mode")

# Read-only weekly time programs (not plain objects: read every 10 minutes, see
# coordinator). Key -> (label, label NL, selected-program object, day index base
# per program 1..3). Day objects are Structs on sub 1: [count] + up to 6 slots of
# [activity][setpoint type][time in 10-minute steps].
TIME_PROGRAMS: dict[str, tuple[str, str, tuple[int, int], tuple[int, int, int]]] = {
    "ch_time_program": ("Heating time program", "Klokprogramma verwarming",
                        (0x3458, 1), (0x3431, 0x3438, 0x343F)),
    "dhw_time_program": ("Hot water time program", "Klokprogramma warm water",
                         (0x3653, 1), (0x363E, 0x3645, 0x364C)),
}

# Tuner = Simple + status / error info + the time programs
TUNER_KEYS = DEFAULT_KEYS + [
    k for k in ("dhw_active", "dhw_activity", "three_way_valve", "season_mode",
                "blocking_code", "locking_code", "warning_code")
    if k not in DEFAULT_KEYS
] + list(TIME_PROGRAMS)

SETPOINT_TYPES = {0x00: "eco", 0x10: "comfort", 0x20: "away", 0x30: "morning",
                  0x40: "evening", 0x50: "custom"}
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


TIME_PROGRAM_DAY_SIZE = 19
SETPOINT_CODES = {v: k for k, v in SETPOINT_TYPES.items()}


def encode_time_program_day(slots: list[tuple[str, str]]) -> bytes:
    """[("06:00", "comfort"), ("22:00", "eco")] -> the 19-byte day Struct.

    [count] + up to 6 slots of [activity=0][setpoint type][time in 10-minute steps],
    zero padded. Raises ValueError for more than 6 slots, unknown types, times that are
    not on a 10-minute step or not strictly ascending.
    """
    if len(slots) > 6:
        raise ValueError("at most 6 switch points per day")
    out = bytearray([len(slots)])
    last = -1
    for hhmm, kind in slots:
        if kind not in SETPOINT_CODES:
            raise ValueError(f"unknown setpoint type {kind!r} ({', '.join(SETPOINT_CODES)})")
        try:
            h, m = (int(x) for x in hhmm.split(":")[:2])
        except ValueError as err:
            raise ValueError(f"bad time {hhmm!r}, use HH:MM") from err
        if not (0 <= h <= 23 and 0 <= m <= 59) or m % 10:
            raise ValueError(f"time {hhmm!r} must be HH:MM in 10-minute steps")
        t = h * 6 + m // 10
        if t <= last:
            raise ValueError("switch points must be in ascending time order")
        last = t
        out += bytes([0x00, SETPOINT_CODES[kind], t])
    return bytes(out.ljust(TIME_PROGRAM_DAY_SIZE, b"\x00"))


def time_program_object(key: str, program: int, day: str) -> tuple[int, int]:
    """(index, sub) of one day of program 1..3 for 'ch_time_program' / 'dhw_time_program'."""
    bases = TIME_PROGRAMS[key][3]
    if not 1 <= program <= len(bases):
        raise ValueError(f"program must be 1..{len(bases)}")
    return bases[program - 1] + WEEKDAYS.index(day), 1


def decode_time_program_day(data: bytes | None) -> list[tuple[str, str]] | None:
    """Day Struct -> [("06:00", "comfort"), ...]; None if not decodable."""
    if not data:
        return None
    count = data[0]
    if count > 6 or len(data) < 1 + 3 * count:
        return None
    out = []
    for i in range(count):
        _activity, kind, t = data[1 + 3 * i: 4 + 3 * i]
        if t > 143:
            return None
        out.append((f"{t // 6:02d}:{(t % 6) * 10:02d}", SETPOINT_TYPES.get(kind, f"0x{kind:02x}")))
    return out


def extras_for_model(model: str | None) -> tuple[Extra, ...]:
    """Return optional datapoints supported by the given controller model."""
    if not model:
        return EXTRAS
    return tuple(e for e in EXTRAS if model not in e.unsupported_models)


TOD_EPOCH = dt.datetime(1984, 1, 1)


def decode_time_of_day(data: bytes | None) -> dt.datetime | None:
    """CANopen TIME_OF_DAY (6 bytes): u32 ms since midnight + u16 days since 1984-01-01.

    The controller keeps local (wall clock) time, so this is a naive local datetime.
    All zeros = never set (e.g. anti-legionella never completed).
    """
    if not data or len(data) != 6:
        return None
    ms = int.from_bytes(data[:4], "little") & 0x0FFFFFFF  # top 4 bits reserved
    days = int.from_bytes(data[4:], "little")
    if (ms == 0 and days == 0) or days == 0xFFFF or ms >= 86_400_000:
        return None
    return TOD_EPOCH + dt.timedelta(days=days, milliseconds=ms)


_SIZE = {"i8": 1, "u8": 1, "bool": 1, "i16": 2, "u16": 2, "i32": 4, "u32": 4}
_NONE = {
    "i8": 0x80,
    "u8": 0xFF,
    "i16": 0x8000,
    "u16": 0xFFFF,
    "i32": 0x80000000,
    "u32": 0xFFFFFFFF,
}


def decode_raw(
    vtype: str,
    data: bytes | None,
    scale: float = 1,
    enum_map: dict[int, str] | None = None,
) -> float | int | bool | str | dt.datetime | None:
    """Turn raw LE datapoint bytes into a value (None = not available)."""
    if not data:
        return None
    if vtype == "tod":
        return decode_time_of_day(data)
    if vtype == "time10":  # u8 in 10-minute steps since midnight -> "HH:MM"
        if len(data) != 1 or data[0] > 143:
            return None
        return f"{data[0] // 6:02d}:{(data[0] % 6) * 10:02d}"
    if vtype == "code":  # raw u8 status/error code (255 = none), kept as is
        return data[0] if len(data) == 1 else None
    if vtype == "bool":
        return data[0] != 0 if len(data) == 1 else None
    if vtype == "yesno":
        return bool(data[0]) if len(data) == 1 and data[0] in (0, 1) else None
    if vtype == "enum":
        if len(data) not in (1, 2):
            return None
        raw = int.from_bytes(data, "little")
        sentinel = 0xFF if len(data) == 1 else 0xFFFF
        if raw == sentinel and (enum_map is None or raw not in enum_map):
            return None
        return enum_map.get(raw, "unknown") if enum_map is not None else raw
    if vtype == "u32":
        raw = uint32(data)
        if raw is None:
            return None
        return raw if scale == 1 else round(raw / scale, 3)

    size = _SIZE.get(vtype)
    if size is None or len(data) != size:
        return None
    raw = int.from_bytes(data, "little")
    if raw == _NONE[vtype]:
        return None
    if vtype == "i8" and raw >= 0x80:
        raw -= 0x100
    elif vtype == "i16" and raw >= 0x8000:
        raw -= 0x10000
    elif vtype == "i32" and raw >= 0x80000000:
        raw -= 0x100000000
    return raw if scale == 1 else round(raw / scale, 3)


def decode(extra: Extra, data: bytes | None) -> float | int | bool | str | None:
    return decode_raw(extra.vtype, data, extra.scale, extra.enum_map)


def block_bytes(extra: Extra, block: bytes) -> bytes | None:
    size = _SIZE.get(extra.vtype, 1)
    end = extra.sub + size
    return block[extra.sub:end] if len(block) >= end else None
