# Remeha Bluetooth (unofficial)

> Community project. Not made, endorsed or supported by Remeha / BDR Thermea.
> "Remeha" is used only to say which heat pumps this works with.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=martijnvwezel&repository=remeha-bluetooth-ha&category=integration)

See and control your Remeha heat pump (Confida, Elga Ace, Eria, R290 ...) in Home Assistant
through the **Bluetooth module that is already inside the heat pump** (`EHC-07`, `EHC-16`, ...).

- No cloud, no account, no extra hardware, no gateway (GTW-08) needed.
- All you need is the **6-digit PIN** on the sticker of the Bluetooth module.

<img src="docs/sensors.png" width="300" alt="Heat pump sensors in Home Assistant"> <img src="docs/controls.png" width="300" alt="Heat pump controls in Home Assistant">

## What you get

| | |
|---|---|
| 📊 **See** | What it is doing right now (heating, hot water, standby, defrost ...), COP now and since installation, outdoor / flow / return / hot water temperatures, water pressure, power and heat output, electricity used and heat delivered (works in the Energy dashboard). |
| 🔎 **More detail** (optional) | Status and error codes, 3-way valve, season, weekly time programs, compressor and pump data, operating hours ... |
| 🎛️ **Change settings** (optional, off by default) | Thermostat card, room setpoint, zone mode, hot water on/off and temperatures, silent mode (also night hours), summer/winter switch, heating curve, weekly time programs ... |

### New in 0.6

- **Legionella protection**: see if the anti-legionella program is on, when it last ran and if a
  run is overdue. Read only, on every level (see [Legionella protection](#legionella-protection)).

### New in 0.4

- **Three levels** to choose how much you see: *Simple*, *Tuner* or *Advanced* (see below).
- **Many more settings you can change**, the same ones a GTW-08 gateway offers: hot water mode,
  silent mode with start/end time, summer/winter threshold, bivalent temperature and more.
- **Weekly time programs**: read them, and change them with one action.
- **Reset to default selection**: one tick puts your list of entities back to the standard one.
- Works on the Elga Ace (`EHC-07`) too, and the Confida (`EHC-16`) values are read the proven way.

## Install (5 minutes)

1. Home Assistant must be **close to the heat pump** (a few metres, same floor is best) and have
   Bluetooth: built-in Bluetooth, or a USB Bluetooth stick on the Home Assistant machine.
2. Get the integration:
   - **Home Assistant 2026.11 or newer**: Settings → **Marketplace** → *Add from link* →
     `https://github.com/martijnvwezel/remeha-bluetooth-ha` → *Add* (connect GitHub when asked),
     then open **Remeha Bluetooth** → *Install*.
   - **Older versions**: install [HACS](https://hacs.xyz), click the **Open in HACS** button above
     (or HACS → ⋮ → *Custom repositories* → the link above, type *Integration*), then *Download*.
3. Restart Home Assistant (Settings → ⋮ → *Restart Home Assistant*).
4. Settings → **Devices & services**. Your heat pump shows up under **Discovered**
   (named `EHC-07_...`, `EHC-16_...`, etc.). Click **Add**.
5. Type the PIN from the sticker → **Submit**. Wait up to a minute. Done:
   you now have a device **Heat pump** with sensors like `sensor.heat_pump_cop`.

**Updates** show up by themselves under Settings → **Updates**. Click *Install*, then restart.

Manual install? Copy the folder `custom_components/remeha_bluetooth` into
`/config/custom_components/` and restart.

## Choose how much you see: Simple, Tuner or Advanced

Settings → Devices & services → **Remeha Bluetooth** → ⚙️ (*Configure*) → **Level**.
You can switch at any time; nothing on the heat pump changes.

| Level | For who | What you get |
|---|---|---|
| **Simple** (default) | Most people | The standard set: status, COP, temperatures, water pressure, power, energy, legionella protection. |
| **Tuner** | You want to understand and fine-tune | Simple + hot water active, 3-way valve, season, error codes and the weekly time programs. |
| **Advanced** | Tinkerers | Starts with the Tuner set; tick or untick anything your heat pump offers (compressor, pump, refrigerant temperatures, hours and starts, backup energy ...). |

**Reset to default selection** (same screen) puts the ticked list back to the standard one of the
chosen level. It only changes which entities you see; it never writes anything to the heat pump.

<img src="docs/options-level.png" width="300" alt="Options: Level (Simple / Tuner / Advanced), Allow writing settings, Reset to default selection"> <img src="docs/options-advanced.png" width="300" alt="Advanced: pick the datapoints you want to see">

With **Advanced**, *Submit* opens a second screen where you tick the datapoints (and, with writing
allowed, the settings) you want.

## Change settings from Home Assistant (optional)

This is **off by default**: nothing is ever written to your heat pump unless you switch it on.

1. Settings → Devices & services → **Remeha Bluetooth** → ⚙️ → tick **Allow writing settings** → *Submit*.
2. Open the **Heat pump** device. You now see a **Controls** card (and **Configuration** for the
   expert settings). Change a value and it is sent to the heat pump.

   <img src="docs/configuration.png" width="300" alt="Configuration card with the heating curve and other expert settings">

What you can change depends on the level:

| Level | What you can change |
|---|---|
| **Simple** | Zone mode (schedule / manual / frost protection / temporary), manual and temporary room temperature, hot water comfort and eco temperature, hot water on/off, silent mode on/off |
| **Tuner** | + hot water mode (schedule / manual / off), hot water ECO (heat pump only) or Comfort (with backup), which time program is used, silent mode level and night hours, summer/winter threshold, forced summer mode |
| **Tuner** (Configuration card) | Heating curve (slope and base point), hot water hysteresis and run times, bivalent temperature, summer/winter neutral band |
| **Advanced** | + ~230 more settings straight from the heat pump's own menu (EHC-16), each with the limits the heat pump itself allows |

**Good to know**

- Every change is checked: the integration reads the value back after writing it.
- The heat pump refuses values outside its own limits, but it **does accept any valid value**.
  Not sure what a setting does? Leave it alone, or look it up in your Remeha manual first.
  This goes especially for the heating curve and the settings in *Configuration*.
- A setting can also be changed in the Remeha app or on the display; Home Assistant shows the
  new value within 30 seconds.

### Thermostat

With *Allow writing settings* on (any level) you also get a **Thermostat** for the heating zone
(CIRCA). Add it to a dashboard with the standard *Thermostat* card.

- **Big number**: the room temperature the heat pump is aiming for. Turn it to change it:
  - in **Manual** this changes the manual room temperature (CP200);
  - in **Schedule** this sets the *temporary* room temperature (CP510), the heat pump's
    "change until the next switch point";
  - in **Frost protection** pick another mode first.
- **Small number**: the measured room temperature. Empty when there is no room sensor
  (often the case on a Confida without a room thermostat).
- **Presets**: Schedule, Manual, Frost protection (and *Temporary*, which only shows up by itself).
- **Cooling** only appears when your heat pump has cooling switched on (installer setting
  AP028). You then choose *Heat/Cool* (automatic by season) or *Cool* (forced cooling, AP015).

### Weekly time programs

In **Tuner** you see the heating and hot water time programs (today's switch points, and every
day in the attributes). To change one, go to **Developer tools → Actions**, pick
*Remeha Bluetooth: Set time program* and fill it in, or use this YAML:

```yaml
action: remeha_bluetooth.set_time_program
data:
  kind: heating          # heating or hot_water
  program: 1             # 1, 2 or 3
  days: [monday, tuesday, wednesday, thursday, friday]
  switch_points:         # up to 6 per day, in time order, in steps of 10 minutes
    - {time: "06:30", type: comfort}
    - {time: "22:00", type: eco}
```

Types: `eco`, `comfort`, `away`, `morning`, `evening`, `custom`. Needs *Allow writing settings*.

## Track the heat pump in the Energy dashboard

1. Settings → Dashboards → **Energy** (or open the Energy dashboard → ⋮ → *Energy settings*).
2. Under **Individual devices** click **Add device**.
3. Pick **Heat pump Electricity used total** → *Save*.

Bars appear from the next full hour. Want the split between heating and hot water?
Also add **Electricity used heating** and **Electricity used hot water**, and set
*Upstream device* of both to **Electricity used total**, so nothing is counted twice.

Heat delivered ÷ electricity used = your average COP (also shown as *Average COP (SPF)*).

## Status

In **Advanced**, *BL1 contact* (HM004) and *BL2 contact* (HM005) report the
multifunction inputs as `open`, `closed` or `off`. These read-only diagnostics
show what the controller sees. Whether a contact corresponds to a tariff or a
blocking request depends on the installation and configured polarity.

In **Advanced**, select *Hot water operating mode* (DM009) and *Hot water activity*
(DM019) to see whether the stored program is actually in use. The valve counters
(DC002 cycles, DC003 hours) track time spent in the hot water position separately
from compressor starts and hours during hot water production (DC004, DC005).
Use changes over the same interval when comparing these with the overall compressor
counters (PC002, PC003). These optional readings were checked on an EHC-08 and
do not require enabling writes.

**Status** shows what the heat pump is doing (the AM012 code from the Remeha app):
*Heating*, *Hot water*, *Heat demand*, *Standby*, *Pump post-run*, *Frost protection* ...
**Sub status** (diagnostic) gives the detail, e.g. *Normal internal setpoint* or *Defrost with HP*.
Handy for automations, like "notify me when it starts making hot water".

## Legionella protection

Legionella bacteria can grow in a hot water tank that stays lukewarm. Most heat pumps therefore
heat the tank to a high temperature now and then: the **anti-legionella** program. It is not always switched
on. These sensors (read only, on Simple and Tuner; in *Advanced* tick them in the list) let you
check it:

| Sensor | What it means |
|---|---|
| **Anti-legionella schedule** (DP004) | *Off*, *Weekly*, *Daily* or *External control*. |
| **Anti-legionella enabled** | On when the program is switched on. |
| **Anti-legionella status** | *Not running*, *Heating up tank* or *Disinfecting* (holding the temperature). |
| **Last anti-legionella run** | When the last run finished successfully. *Unknown* = it never completed one. |
| **Anti-legionella overdue** | On when the last run is more than 8 days ago (weekly) or 2 days (daily). *Unknown* when the schedule is off. |
| Setpoint, start day, start time, duration (diagnostic) | The program settings: e.g. 65 °C, Saturday 03:00, 10 minutes. |

A **weekly** run is the usual setting. Check that it is enabled; if it is *Off* or you are not sure
what is right for your installation, ask your installer. This integration does not change it.

## Problems

| What you see | What to do |
|---|---|
| *No module found* | Home Assistant is too far away from the heat pump, or Bluetooth is off. |
| *Module refused this PIN* | Check the sticker; wait 1 minute (the module locks after a wrong PIN). |
| *Could not connect* / entities *unavailable* | Close the Remeha app on phones nearby: the module allows **one connection at a time**. |
| A sensor stays *Unknown* | Your model doesn't have that value (e.g. no room sensor or no backup boiler). Hide it, or switch it off in *Advanced*. |
| A setting shows an error after changing it | The heat pump refused the value (outside its limits). The old value stays. |

While Home Assistant is connected, the Remeha app can't connect, and the other way round.

## Nederlands, kort

**Installeren:** zet Home Assistant (met Bluetooth) in de buurt van de warmtepomp, installeer deze
integratie via *Instellingen → Marketplace → Toevoegen via link* (of HACS op oudere versies),
herstart, en klik bij *Instellingen → Apparaten & diensten* op **Toevoegen** bij `EHC-07_...` /
`EHC-16_...`. Vul de 6-cijferige pincode van de sticker in. Klaar.

**Stroomverbruik volgen:** *Energie-instellingen → Individuele apparaten → Apparaat toevoegen*
→ kies **Heat pump Electricity used total**.

**Meer zien:** *Remeha Bluetooth → ⚙️ Configureren → Niveau*:
- **Simple**: de standaardset (genoeg voor de meeste mensen);
- **Tuner**: plus status, foutcodes en klokprogramma's;
- **Advanced**: zelf aanvinken wat je wilt zien.

**Legionella:** op elk niveau zie je of het anti-legionellaprogramma aan staat (*Anti-legionella
frequentie*: uit / wekelijks / dagelijks / extern), wanneer het voor het laatst gelukt is en of een
run *te laat* is. Wekelijks is de gebruikelijke instelling; staat het uit of twijfel je, vraag het
je installateur. De integratie leest dit alleen, er wordt niets aangepast.

*Terug naar standaardselectie* zet alleen de lijst met entiteiten terug; er wordt niets naar de
warmtepomp geschreven.

**Instellingen aanpassen** (staat standaard uit): vink *Instellingen laten schrijven* aan. Je kunt
dan o.a. de kamertemperatuur, zonemodus, warm water, stille modus (ook de nachturen), de
zomer/winter-grens, de stooklijn en de klokprogramma's aanpassen. De warmtepomp weigert waarden
buiten zijn grenzen, maar neemt elke geldige waarde over: twijfel je, laat het dan staan.

**Thermostaat:** met *Instellingen laten schrijven* aan krijg je ook een **Thermostaat** voor de
verwarmingszone (CIRCA), voor de standaard *Thermostaat*-kaart. Draai aan de temperatuur: in
*Handmatig* past dat de handmatige kamertemperatuur aan, in *Klokprogramma* zet het de tijdelijke
kamertemperatuur (CP510). Koelen zie je alleen als koelen op de warmtepomp aan staat
(AP028).

## Tested on

| Heat pump | Controller | Status |
|---|---|---|
| Remeha Confida | `EHC-16` | ✅ verified live: all sensors, all controls, the ~230 menu settings (read) and time programs |
| Remeha Elga Ace | `EHC-07` | ✅ sensors verified live; controls not tested yet ([#7](https://github.com/martijnvwezel/remeha-bluetooth-ha/issues/7)) |
| Other `EHC-*` / `CU-*` (Elga Ace `EHC-12`/`EHC-15`, Mercuria Ace, Eria Tower, Calenta/Tzerra Ace ...) | | ❔ should work (same objects), not tested yet |

Got another model? Please open an issue with your controller name (shown on the device
page) and whether the values match the heat pump display.

## Technical details

<details>
<summary>Controls: codes and objects</summary>

| Level | Control | Code | Object | Type / scale | Range |
|---|---|---|---|---|---|
| Simple | Zone mode | CP320 | `0x341F:1` | enum | – |
| Simple | Manual / temporary room setpoint | CP200 / CP510 | `0x3413:1` / `0x3451:1` | U16, 0.1 °C | 5–30 °C |
| Simple | Hot water comfort / eco setpoint | DP070 / DP080 | `0x3654:1` / `0x3655:1` | U16, 0.01 °C | 40–65 / 10–60 °C |
| Simple | Hot water on/off | AP017 | `0x3013` | on/off | – |
| Simple | Silent mode on/off (on = level 1) | HP058 | `0x233A` | enum | – |
| Tuner | Hot water mode | DP200 | `0x3661:1` | enum | – |
| Tuner | Hot water ECO / Comfort | DP051 | `0x3634` | enum | – |
| Tuner | Selected time program heating / hot water | CP570 / DP060 | `0x3458:1` / `0x3653:1` | enum | 1–3 |
| Tuner | Silent mode level | HP058 | `0x233A` | enum | off, 1, 2 |
| Tuner | Silent mode start / end | HP094 / HP095 | `0x235E` / `0x235F` | 10-minute steps | 00:00–23:50 |
| Tuner | Summer/winter threshold | AP073 | `0x303A` | U16, 0.01 °C | 10–30.5 °C |
| Tuner | Forced summer mode | AP074 | `0x303B` | on/off | – |
| Tuner (config) | Heating curve slope / base point | CP230 / CP210 | `0x3416:1` / `0x3414:1` | U8 0.1 / U16 0.1 °C | 0.1–4.0 / 15–90 °C |
| Tuner (config) | Hot water hysteresis | DP120 | `0x3659:1` | U16, 0.01 °C | 2–40 °C |
| Tuner (config) | Max hot water run time / min heating time between runs | DP047 / DP048 | `0x3630` / `0x3631` | U8, hours | 1–10 / 0–10 h |
| Tuner (config) | Bivalent temperature | HP000 | `0x2300` | I16, 0.01 °C | −10–20 °C |
| Tuner (config) | Neutral band summer/winter | AP075 | `0x303C` | U16, 0.01 °C | 0–20 °C |

Advanced adds the writable settings from the heat pump's menu (`0x502B`, EHC-16 only), named
`CODE name` in Dutch as in the Remeha app. Installer settings behind the extra level-5
authorization are not offered yet. Zone parameters use the first zone (CIRCA).

</details>

<details>
<summary>How it works</summary>

See [`spec_folder/SPEC.md`](spec_folder/SPEC.md). In short: BLE bonding with the PIN,
two fixed challenge/response handshakes, then reads every 30 s. On `EHC-16` the core
values come from the `0x501D` monitoring block (one read, offsets verified live); on
other controllers from batched `GetList` (`0x08`) reads of standard CANopen objects.

Writes: read → write (op `0x04`, values over 4 bytes in segments like `GetList`) → read back.
Reply `0x05` = accepted, `0x06` + SDO abort = refused. Time program day: `[count]` + up to 6
slots of `[activity][setpoint type][time / 10 min]`. Thanks to
[mcc-tweakers/esphome-remeha-confida](https://github.com/mcc-tweakers/esphome-remeha-confida).

</details>

## Development

```
pip install -r requirements_test.txt
pytest                        # flow + sensor + protocol tests with a fake gateway
python3 tools/try_client.py   # talk to a real module from a Linux laptop
```

**Releases are automatic:** bump `version` in `custom_components/remeha_bluetooth/manifest.json`
in your PR. After it is merged to `main`, GitHub Actions runs the tests and publishes release
`v<version>` (with release notes from the merged PRs). Merges without a version bump release nothing.

## Support

[!["Buy Me A Coffee"](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)](https://www.buymeacoffee.com/muino)

MIT licensed. Not affiliated with Remeha / BDR Thermea.
