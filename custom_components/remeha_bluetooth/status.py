"""Remeha / BDR Thermea OBD status and enum tables."""

# AM012 (0x500F:0) DeviceState -> state key (translated in strings.json)
STATUS = {
    0: "standby",
    1: "heat_demand",
    2: "generator_start",
    3: "heating",
    4: "hot_water",
    5: "generator_stop",
    6: "pump_post_run",
    7: "cooling",
    8: "controlled_stop",
    9: "blocking",
    10: "locking",
    11: "load_test_min",
    12: "load_test_ch_max",
    13: "load_test_dhw_max",
    15: "manual_heat_demand",
    16: "frost_protection",
    17: "deaeration",
    18: "control_unit_cooling",
    19: "reset",
    20: "auto_filling",
    21: "halted",
    22: "forced_calibration",
    23: "factory_test",
    24: "hydronic_balancing",
    200: "device_mode",
    254: "unknown",
}

# AM014 (0x5011:0) DeviceSubStatus -> English text (shown as-is)
SUBSTATUS = {
    0: "Standby",
    1: "AntiCycling",
    2: "CloseHydraulicValve",
    3: "ClosePump",
    4: "Waiting for start condition",
    10: "CloseExtGasValve",
    11: "StartToGlueGasValve",
    12: "CloseFlueGasValve",
    13: "FanToPrePurge",
    14: "WaitForReleaseSignal",
    15: "BurnerOnCommandToSu",
    16: "VpsTest",
    17: "PreIgnition",
    18: "Ignition",
    19: "FlameCheck",
    20: "Interpurge",
    21: "Generator starting",
    30: "Normal internal setpoint",
    31: "Limited internal setpoint",
    32: "NormalPowerControl",
    33: "Gradient level 1 power control",
    34: "Gradient level 2 power control",
    35: "Gradient level 3 power control",
    36: "ProtectFlamePwrCtrl",
    37: "StabilizationTime",
    38: "ColdStart",
    39: "ChResume",
    40: "SuRemoveBurner",
    41: "FanToPostPurge",
    42: "OpenExtFlueGasValve",
    43: "StopFanToFlueGVRpm",
    44: "StopFan",
    45: "LimitedPwrOnTflueGas",
    46: "AutoFillingInstallation",
    47: "AutoFillingTopUp",
    48: "Reduced Set Point",
    49: "Offset adaption",
    60: "PumpPostRunning",
    61: "OpenPump",
    62: "OpenHydraulicValve",
    63: "Start anticycle time",
    65: "Compressor relieved",
    66: "HP Tmax backup on",
    67: "Outdoor limit HP off",
    68: "HP stop by hybrid",
    69: "Defrost with HP",
    70: "Defrost with backup",
    71: "Defrost HP backup",
    72: "Source pump backup",
    73: "HP flow over Tmax",
    74: "Source pump post run",
    75: "HP off high humidity",
    76: "HP off water flow",
    78: "Humidity setpoint",
    79: "Generators relieved",
    80: "HP relieved cooling",
    81: "HP stop outdoor temp",
    82: "HP off flow Tmax",
    83: "Deair pump valve CH",
    84: "Deair pump valve DHW",
    85: "Deair valve CH",
    86: "Deair valve DHW",
    88: "BL backup off",
    89: "BL HP off",
    90: "BL HP backup off",
    91: "Low tariff",
    92: "PV with HP",
    93: "PV HP and backup",
    94: "BL Smart Grid",
    95: "WaitingForWaterpress",
    96: "NoProducerAvailable",
    97: "Increased min power",
    98: "Decreased max power",
    102: "Free cool pump off",
    103: "Free cool pump on",
    104: "Source pump pre run",
    105: "Calibration",
    106: "Blocking active",
    107: "Warm up",
    108: "Defrost curative",
    109: "Defrost preventive",
    200: "Initialising Done",
    201: "Initialising Csu",
    202: "Init identifiers",
    203: "Init BL parameter",
    204: "Init safety unit",
    205: "Init blocking",
    254: "StateUnknown",
    255: "Safety unit out of resets",
}

# AM037 (0x5028:0) CH_DHW
THREE_WAY_VALVE = {
    0: "ch",
    1: "dhw",
    2: "none",
}

# HM004 / HM005: contact position, independent of input function and polarity.
CONTACT_POSITION = {0: "open", 1: "closed", 2: "off"}

# AM091 (0x50A7:0) SeasonMode
SEASON_MODE = {
    0: "winter",
    1: "frost_protection",
    2: "summer_neutral",
    3: "summer",
}

# 0x434A:0 / CM200 (0x541D:1) currentHeatingMode
HEATING_MODE = {
    0: "standby",
    1: "heating",
    2: "cooling",
}

# CM120 (0x5410:1) ModeZoneWorking
ZONE_MODE = {
    0: "scheduling",
    1: "manual",
    2: "antifrost",
    3: "temporary",
    4: "external",
}

# CM130 (0x5413:1) ZoneCurrentActivity
ZONE_ACTIVITY = {
    0: "antifrost",
    1: "reduced",
    2: "comfort",
    3: "antilegionella",
}

# CP020 (0x3404:1) ZoneFunction
ZONE_FUNCTION = {
    0: "disabled", 1: "direct", 2: "mixing_circuit", 3: "swimming_pool",
    4: "high_temperature", 5: "fan_convector", 6: "dhw_tank", 7: "electric_dhw",
    8: "time_program", 9: "process_heat", 10: "layered_dhw", 11: "integrated_dhw",
    12: "commercial_dhw", 13: "fresh_water_station", 14: "gas_process_heat",
    31: "external_fresh_water_station", 200: "bsb", 254: "occupied",
}

# CP730 has an extra speed at zero; the other five values shift by one.
ZONE_COOL_DOWN_SPEED = {0: "slowest", 1: "slower", 2: "normal", 3: "faster", 4: "fastest"}
ZONE_HEAT_UP_SPEED = {0: "extra_slow", **{i + 1: v for i, v in ZONE_COOL_DOWN_SPEED.items()}}

# CP780 (0x3471:1)
ZONE_CONTROL_STRATEGY = {0: "automatic", 1: "room", 2: "outdoor", 3: "outdoor_and_room"}

# DP004 (0x3604:0) AntiLegionella: how often the hot water tank is disinfected
ANTI_LEGIONELLA_FREQUENCY = {0: "off", 1: "weekly", 2: "daily", 3: "external"}

# 0x561E:1 / DM061 AntilegionellaStatus: the anti-legionella run right now
ANTI_LEGIONELLA_STATUS = {0: "idle", 1: "heating_up", 2: "disinfecting"}

# DP430 (0x3686:1) DayOfWeek
DAY_OF_WEEK = {1: "monday", 2: "tuesday", 3: "wednesday", 4: "thursday", 5: "friday",
               6: "saturday", 7: "sunday"}
