#!/usr/bin/env python3
"""Write the names & enum states from catalog.py into strings.json and translations/{en,nl}.json.

Run after adding a datapoint to catalog.py:  python3 tools/gen_translations.py
"""
import importlib
import json
import sys
import types
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "custom_components" / "remeha_bluetooth"
pkg = types.ModuleType("remeha_pkg")
pkg.__path__ = [str(PKG)]
sys.modules["remeha_pkg"] = pkg
catalog = importlib.import_module("remeha_pkg.catalog")
controls = importlib.import_module("remeha_pkg.controls")

TEXT = {
    "en": {
        "init_title": "Which sensors and settings?",
        "init_desc": "**Simple**: the standard set (temperatures, COP, energy, status, power).\n\n**Tuner**: Simple plus hot water / silent mode / summer-winter settings, the heating curve, status and error codes and the weekly time programs.\n\n**Advanced**: the Tuner set ticked, plus choose yourself from the full list (including every writable setting the heat pump reports).",
        "mode": "Level",
        "simple": "Simple (recommended)",
        "tuner": "Tuner: settings for fine-tuning",
        "advanced": "Advanced: choose from the full list",
        "reset": "Reset to default selection",
        "reset_desc": "Put the ticked datapoints and settings back to the defaults of the chosen level. Only changes which entities Home Assistant shows; nothing is written to the heat pump.",
        "controls": "Settings (writable)",
        "adv_title": "Choose datapoints",
        "adv_desc": "Tick what you want to see. Datapoints are read in batches over Bluetooth every 30 seconds. The code in brackets is the parameter code from the Remeha app.",
        "extras": "Datapoints",
        "allow_write": "Allow writing settings (experimental)",
        "allow_write_desc": "Adds controls to change settings on the heat pump over Bluetooth (which ones depends on the level). Off by default.",
    },
    "nl": {
        "init_title": "Welke sensoren en instellingen?",
        "init_desc": "**Eenvoudig**: de standaardset (temperaturen, COP, energie, status, vermogen).\n\n**Tuner**: Eenvoudig plus instellingen voor warm water, stille modus en zomer/winter, de stooklijn, status- en foutcodes en de klokprogramma's.\n\n**Geavanceerd**: de Tuner-set aangevinkt, plus zelf kiezen uit de volledige lijst (inclusief elke schrijfbare instelling die de warmtepomp meldt).",
        "mode": "Niveau",
        "simple": "Eenvoudig (aanbevolen)",
        "tuner": "Tuner: instellingen voor fijnafstemming",
        "advanced": "Geavanceerd: kies uit de volledige lijst",
        "reset": "Terug naar standaardselectie",
        "reset_desc": "Zet de aangevinkte datapunten en instellingen terug naar de standaard van het gekozen niveau. Verandert alleen welke entiteiten Home Assistant toont; er wordt niets naar de warmtepomp geschreven.",
        "controls": "Instellingen (schrijfbaar)",
        "adv_title": "Kies datapunten",
        "adv_desc": "Vink aan wat je wilt zien. Datapunten worden gebundeld per 30 seconden over Bluetooth uitgelezen. De code tussen haakjes is de parametercode uit de Remeha-app.",
        "extras": "Datapunten",
        "allow_write": "Instellingen laten schrijven (experimenteel)",
        "allow_write_desc": "Voegt bedieningselementen toe om instellingen van de warmtepomp via Bluetooth aan te passen (welke hangt af van het niveau). Standaard uit.",
    },
}

SERVICE_TEXT = {
    "en": {
        "name": "Set time program",
        "description": "Write the switch points of one or more days of a weekly program to the heat pump. Needs 'Allow writing settings'. Read back after writing.",
        "fields": {
            "kind": {"name": "Program for", "description": "heating or hot_water"},
            "program": {"name": "Program", "description": "Weekly program 1, 2 or 3"},
            "days": {"name": "Days", "description": "Days to set (monday ... sunday)"},
            "switch_points": {"name": "Switch points",
                              "description": "Up to 6, ascending: {time: HH:MM (10-minute steps), type: eco | comfort | away | morning | evening | custom}"},
        },
    },
    "nl": {
        "name": "Klokprogramma instellen",
        "description": "Schrijf de schakelmomenten van een of meer dagen van een weekprogramma naar de warmtepomp. Vereist 'Instellingen laten schrijven'. Wordt na het schrijven teruggelezen.",
        "fields": {
            "kind": {"name": "Programma voor", "description": "heating (verwarming) of hot_water (warm water)"},
            "program": {"name": "Programma", "description": "Weekprogramma 1, 2 of 3"},
            "days": {"name": "Dagen", "description": "Dagen om in te stellen (monday ... sunday)"},
            "switch_points": {"name": "Schakelmomenten",
                              "description": "Maximaal 6, oplopend: {time: HH:MM (stappen van 10 minuten), type: eco | comfort | away | morning | evening | custom}"},
        },
    },
}

CONTROL_STATES = {
    "en": {
        "set_dhw_mode": {"scheduling": "Schedule", "manual": "Manual", "off": "Off"},
        "set_dhw_boost": {"heat_pump_only": "ECO (heat pump only)",
                          "heat_pump_and_backup": "Comfort (heat pump + backup)"},
        "set_ch_time_program": {"program_1": "Program 1", "program_2": "Program 2",
                                "program_3": "Program 3"},
        "set_silent_level": {"off": "Off", "level_1": "Level 1", "level_2": "Level 2"},
    },
    "nl": {
        "set_dhw_mode": {"scheduling": "Klokprogramma", "manual": "Handmatig", "off": "Uit"},
        "set_dhw_boost": {"heat_pump_only": "ECO (alleen warmtepomp)",
                          "heat_pump_and_backup": "Comfort (warmtepomp + bijverwarming)"},
        "set_ch_time_program": {"program_1": "Programma 1", "program_2": "Programma 2",
                                "program_3": "Programma 3"},
        "set_silent_level": {"off": "Uit", "level_1": "Niveau 1", "level_2": "Niveau 2"},
    },
}
for _l in CONTROL_STATES.values():
    _l["set_dhw_time_program"] = _l["set_ch_time_program"]

ENUM_STATES = {
    "en": {
        "zone_function": {
            "disabled": "Disabled", "direct": "Direct", "mixing_circuit": "Mixing circuit",
            "swimming_pool": "Swimming pool", "high_temperature": "High temperature",
            "fan_convector": "Fan convector", "dhw_tank": "DHW tank", "electric_dhw": "Electric DHW",
            "time_program": "Time program", "process_heat": "Process heat", "layered_dhw": "Layered DHW",
            "integrated_dhw": "Integrated DHW tank", "commercial_dhw": "Commercial DHW tank",
            "fresh_water_station": "Fresh water station", "gas_process_heat": "Gas process heat",
            "external_fresh_water_station": "External fresh water station", "bsb": "BSB",
            "occupied": "Occupied", "unknown": "Unknown",
        },
        "zone_cool_down_speed": {
            "slowest": "Slowest", "slower": "Slower", "normal": "Normal",
            "faster": "Faster", "fastest": "Fastest", "unknown": "Unknown",
        },
        "zone_control_strategy": {
            "automatic": "Automatic", "room": "Room temperature",
            "outdoor": "Outdoor temperature", "outdoor_and_room": "Outdoor and room temperature",
            "unknown": "Unknown",
        },
        "three_way_valve": {
            "ch": "Heating (CH)",
            "dhw": "Hot water (DHW)",
            "none": "None",
            "unknown": "Unknown",
        },
        "season_mode": {
            "winter": "Winter",
            "frost_protection": "Frost protection",
            "summer_neutral": "Summer neutral",
            "summer": "Summer",
            "unknown": "Unknown",
        },
        "odu_operating_mode": {
            "standby": "Standby",
            "heating": "Heating",
            "cooling": "Cooling",
            "unknown": "Unknown",
        },
        "zone_mode": {
            "scheduling": "Schedule",
            "manual": "Manual",
            "antifrost": "Frost protection",
            "temporary": "Temporary",
            "external": "External",
            "unknown": "Unknown",
        },
        "zone_activity": {
            "antifrost": "Frost protection",
            "reduced": "Reduced",
            "comfort": "Comfort",
            "antilegionella": "Anti-legionella",
            "unknown": "Unknown",
        },
        "zone_heating_mode": {
            "standby": "Standby",
            "heating": "Heating",
            "cooling": "Cooling",
            "unknown": "Unknown",
        },
    },
    "nl": {
        "zone_function": {
            "disabled": "Uitgeschakeld", "direct": "Direct", "mixing_circuit": "Menggroep",
            "swimming_pool": "Zwembad", "high_temperature": "Hoge temperatuur",
            "fan_convector": "Ventilatorconvector", "dhw_tank": "SWW-tank", "electric_dhw": "Elektrisch SWW",
            "time_program": "Tijdprogramma", "process_heat": "Proceswarmte", "layered_dhw": "Gelaagd SWW",
            "integrated_dhw": "Interne SWW-boiler", "commercial_dhw": "Commerciële SWW-boiler",
            "fresh_water_station": "Verswaterstation", "gas_process_heat": "Gasproceswarmte",
            "external_fresh_water_station": "Extern verswaterstation", "bsb": "BSB",
            "occupied": "Bezet", "unknown": "Onbekend",
        },
        "zone_cool_down_speed": {
            "slowest": "Langzaamst", "slower": "Langzamer", "normal": "Normaal",
            "faster": "Sneller", "fastest": "Snelst", "unknown": "Onbekend",
        },
        "zone_control_strategy": {
            "automatic": "Automatisch", "room": "Ruimtetemperatuur",
            "outdoor": "Buitentemperatuur", "outdoor_and_room": "Buiten- en ruimtetemperatuur",
            "unknown": "Onbekend",
        },
        "three_way_valve": {
            "ch": "Verwarmen (CV)",
            "dhw": "Warm water (SWW)",
            "none": "Geen",
            "unknown": "Onbekend",
        },
        "season_mode": {
            "winter": "Winter",
            "frost_protection": "Vorstbeveiliging",
            "summer_neutral": "Zomer neutraal",
            "summer": "Zomer",
            "unknown": "Onbekend",
        },
        "odu_operating_mode": {
            "standby": "Stand-by",
            "heating": "Verwarmen",
            "cooling": "Koelen",
            "unknown": "Onbekend",
        },
        "zone_mode": {
            "scheduling": "Klokprogramma",
            "manual": "Handmatig",
            "antifrost": "Vorstbeveiliging",
            "temporary": "Tijdelijk",
            "external": "Extern",
            "unknown": "Onbekend",
        },
        "zone_activity": {
            "antifrost": "Vorstbeveiliging",
            "reduced": "Verlaagd",
            "comfort": "Comfort",
            "antilegionella": "Anti-legionella",
            "unknown": "Onbekend",
        },
        "zone_heating_mode": {
            "standby": "Stand-by",
            "heating": "Verwarmen",
            "cooling": "Koelen",
            "unknown": "Onbekend",
        },
    },
}


for lang, states in ENUM_STATES.items():
    states["zone_heat_up_speed"] = {
        "extra_slow": "Extra langzaam" if lang == "nl" else "Extra slow",
        **states["zone_cool_down_speed"],
    }


def update(path: Path, lang: str) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    t = TEXT[lang]
    data["options"] = {
        "step": {
            "init": {"title": t["init_title"], "description": t["init_desc"],
                     "data": {"mode": t["mode"], "allow_write": t["allow_write"],
                              "reset_selection": t["reset"]},
                     "data_description": {"allow_write": t["allow_write_desc"],
                                          "reset_selection": t["reset_desc"]}},
            "advanced": {"title": t["adv_title"], "description": t["adv_desc"],
                         "data": {"extras": t["extras"], "controls": t["controls"]}},
        }
    }
    labels = {}
    for e in catalog.EXTRAS:
        name = e.name_nl if lang == "nl" else e.name
        platform = "binary_sensor" if e.binary else "sensor"
        entry: dict = {"name": name}
        if e.key in ENUM_STATES[lang]:
            entry["state"] = ENUM_STATES[lang][e.key]
        data["entity"].setdefault(platform, {})[e.key] = entry
        labels[e.key] = f"{name} ({e.code})" if e.code else name
    for key, (name_en, name_nl, _sel, _bases) in catalog.TIME_PROGRAMS.items():
        name = name_nl if lang == "nl" else name_en
        data["entity"].setdefault("sensor", {})[key] = {"name": name}
        labels[key] = name
    zone_states = {k: v for k, v in ENUM_STATES[lang]["zone_mode"].items()
                   if k in controls.ZONE_MODE.values()}
    for c in controls.CONTROLS:
        name = c.name_nl if lang == "nl" else c.name
        entry = {"name": f"{name} ({c.code})"}
        if c.platform == "select":
            entry["state"] = CONTROL_STATES[lang].get(c.key, zone_states)
        data["entity"].setdefault(c.platform, {})[c.key] = entry
    data.setdefault("services", {})["set_time_program"] = SERVICE_TEXT[lang]
    data["selector"] = {
        "mode": {"options": {"simple": t["simple"], "tuner": t["tuner"],
                             "advanced": t["advanced"]}},
        "extras": {"options": labels},
    }
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


update(PKG / "strings.json", "en")
update(PKG / "translations" / "en.json", "en")
update(PKG / "translations" / "nl.json", "nl")
print("ok")
