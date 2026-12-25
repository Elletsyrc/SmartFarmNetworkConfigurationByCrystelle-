<p align="center"><img src="docs/banner.svg" alt="Smart Rice Farm, a project by Crystelle Villanueva" width="100%"></p>

<p align="center">
<img src="docs/badge-pt.svg" alt="Packet Tracer 9.0.1">
<img src="docs/badge-iot.svg" alt="IoT sensors">
<img src="docs/badge-py.svg" alt="Python generator">
<a href="LICENSE"><img src="docs/badge-lic.svg" alt="MIT License"></a>
</p>

<p align="center">
<a href="#purpose">Purpose</a> | <a href="#network">Network</a> | <a href="#watering-rules">Watering rules</a> | <a href="#how-to-run">How to run</a> | <a href="#step-by-step-walkthrough">Walkthrough</a> | <a href="#tests">Tests</a> | <a href="#troubleshooting">Troubleshooting</a>
</p>

---

## Purpose

A small rice farm where field sensors report to a farm server and a pump keeps the paddy watered without wasting water. Each group of devices has its own VLAN, so a visitor or a hacked sensor can't mess with the pump.

**Where it's at:** the lab file was generated with `build_pkt.py`. It opens in Packet Tracer with all links up, and the IoT setup and rules are walked through [below](#step-by-step-walkthrough). The tests aren't done yet. The watering logic in `logic/` has its own Python tests.

## Problem and solution

| Problem | How this lab answers it |
|---|---|
| Someone has to walk out and check the water | Sensors report to a dashboard |
| The pump runs too long | It stops by itself when the field is full |
| Heavy rain floods the paddy | A drain gate opens and a siren sounds |
| Anyone on the network could switch the pump | Only the farm server can talk to it |

## Network

![Smart rice farm topology in Packet Tracer](screenshots/00-topology.png)

This is the lab open in Packet Tracer. The internet side (a web server, an ISP router and R1) is at the top, with MLS1 routing between the VLANs below it. The office switch holds the farm server and the three PCs. The field switch holds the water level, soil and temperature monitors, plus the pump (the sprinkler), drain gate and siren. All links are green. The readings shown are just starting values, not test results.

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#e5eafa','primaryBorderColor':'#093824','primaryTextColor':'#093824','lineColor':'#bf4e30'}}}%%
flowchart TD
  W[WEB-SRV] --- I[ISP-RTR] --- R[R1 with NAT] --- M[MLS1]
  M --- O[ASW-OFFICE]
  M --- F[ASW-FIELD]
  O --- S[FARM-SRV] & FP[FARMER-PC] & V[VISITOR-PC] & A[ADMIN-PC]
  F --- SE[Water level, soil, temperature]
  F --- AC[Pump, drain gate, siren]
```

| VLAN | Group | Subnet | Can reach |
|---|---|---|---|
| 10 | Sensors | 192.168.10.0/24 | Farm server |
| 20 | Pump, drain, siren | 192.168.20.0/24 | Farm server |
| 30 | Farm server | 192.168.30.0/24 | Sensors and actuators, plus replies to users |
| 40 | Farmer | 192.168.40.0/24 | Dashboard, internet |
| 50 | Visitors | 192.168.50.0/24 | Internet, DNS |
| 99 | Management | 192.168.99.0/24 | SSH, ping, dashboard |

Static addresses: FARM-SRV `.30.10`, ADMIN-PC `.99.50`, water level, soil, temperature `.10.11` to `.13`, pump, drain, siren `.20.11` to `.13`. The farmer and visitor PCs use DHCP.

### Why the rules exist

| Rule | Reason |
|---|---|
| Sensors and actuators talk only to the server | A hacked device can't spread or reach the internet |
| Nothing but the server can send to them (ping from admin aside) | The farmer controls the pump through the dashboard, not directly |
| Server can't start connections to users | Limits damage if the server is compromised |
| Visitors are blocked from all private addresses except DNS | Internet only |
| SSH from VLAN 99 only, sticky port security, unused ports shut | Basic hardening |

## Watering rules

This is loosely based on alternate wetting and drying. The water level is the height in a field tube: **0 is 15 cm below the soil, 15 is the soil surface, 20 is 5 cm above it.**

| Rule name | If | Then |
|---|---|---|
| Pump on | Water level < 1 | PUMP on |
| Pump off | Water level >= 20 | PUMP off |
| Drain | Water level > 20 | DRAIN-GATE open |
| Drain closed | Water level <= 20 | DRAIN-GATE closed |
| Flood alarm | Water level >= 25 | SIREN on |
| Alarm off | Water level < 25 | SIREN off |

For flowering, change "Pump on" to `< 17` so the field stays flooded. The soil and temperature readings are for monitoring only. These numbers are demo values, not farming advice.

The monitor devices stand in for real sensors (the humidity and temperature monitor is the "soil moisture" one) and a lawn sprinkler stands in for the pump.

## How to run

The included lab already has the six watering rules saved. The steps below show how to set it up from a freshly generated file (`build_pkt.py`), so skip anything already in place.

1. Open `labs/smart-rice-farm.pkt` in Packet Tracer 9.0.1 or newer.
2. On R1, MLS1 and both access switches: `enable`, `configure terminal`, `crypto key generate rsa` (2048), `service password-encryption`, `end`, `write memory`.
3. FARM-SRV > Services > IoT: turn the registration server **On**.
4. ADMIN-PC > Desktop > Web Browser: go to `192.168.30.10` and sign up with `farmer` / `Demo-Farm-2026`.
5. On each of the six field devices, open Config, Settings, IoT Server: choose **Remote Server**, address `192.168.30.10`, same login.
6. On the dashboard, open Conditions and add the rules above. Match the units to what your water level monitor shows.
7. Save the file.

Demo network login: `farmadmin` / `Demo-Admin-2026`, enable `Demo-Enable-2026`.

## Step-by-step walkthrough

These screenshots follow the steps in [How to run](#how-to-run). All logins shown are throwaway demo values for this simulation. Never reuse them on real equipment.

### Part 1: Turn on SSH on the network devices

Open each device's **CLI** tab and run:

```text
enable
configure terminal
crypto key generate rsa
2048
service password-encryption
end
write memory
```

When `enable` asks for a password, use `Demo-Enable-2026`. Each device is done when it shows `[OK]` after `write memory`. If you see `Invalid input`, check the prompt: at `(config)#` you're already in configuration mode.

**R1**

![RSA key generated and saved on R1](screenshots/steps/01-r1-ssh.png)

**MLS1**

![RSA key generated and saved on MLS1](screenshots/steps/02-mls1-ssh.png)

**ASW-OFFICE**

![RSA key generated and saved on ASW-OFFICE](screenshots/steps/03-asw-office-ssh.png)

**ASW-FIELD**

![RSA key generated and saved on ASW-FIELD](screenshots/steps/04-asw-field-ssh.png)

### Part 2: Start the IoT server

1. Open **FARM-SRV > Services > IoT** and set the registration server to **On**. The `farmer` account appears in the list once it has been created.

![IoT registration server turned on](screenshots/steps/05-iot-server-on.png)

2. On **ADMIN-PC > Desktop > Web Browser**, go to `192.168.30.10`. Choose **Sign up now** and create `farmer` / `Demo-Farm-2026`.

![Registration server login page](screenshots/steps/06-login-page.png)

3. After signing in, the device list is empty because nothing has registered yet.

![Empty IoT device list](screenshots/steps/07-dashboard-empty.png)

### Part 3: Register the field devices

On each device, open **Config > Settings**, find **IoT Server**, and choose **Remote Server**. Enter address `192.168.30.10`, user `farmer`, password `Demo-Farm-2026`, then click **Connect** (the button reads **Refresh** once connected).

| Device | Gateway |
|---|---|
| WATER-LEVEL, SOIL-MOISTURE, TEMPERATURE | 192.168.10.1 |
| PUMP, DRAIN-GATE, SIREN | 192.168.20.1 |

TEMPERATURE is set up the same way as the other sensors (no separate screenshot).

**WATER-LEVEL**

![WATER-LEVEL pointed at the remote IoT server](screenshots/steps/08-water-level.png)

**SOIL-MOISTURE**

![SOIL-MOISTURE pointed at the remote IoT server](screenshots/steps/09-soil-moisture.png)

**PUMP**

![PUMP pointed at the remote IoT server](screenshots/steps/10-pump.png)

**DRAIN-GATE**

![DRAIN-GATE pointed at the remote IoT server](screenshots/steps/11-drain-gate.png)

**SIREN**

![SIREN pointed at the remote IoT server](screenshots/steps/12-siren.png)

Check the dashboard. This capture shows five devices online; WATER-LEVEL is not listed in it yet. It must be there (it shows up in the rule editor later) before you can finish Part 4.

![Registered devices on the IoT dashboard](screenshots/steps/13-devices-registered.png)

### Part 4: Add the watering rules

1. Open **Conditions** and click **Add**.

![New rule window](screenshots/steps/14-new-rule.png)

2. Name the rule `Pump on` and open the device list in the condition row.

![Device list in the rule editor](screenshots/steps/15-pick-device.png)

3. Pick **WATER-LEVEL** for the condition. In the action row, set **PUMP > Status** to **true**.

![Pump action filled in](screenshots/steps/16-set-action.png)

4. Finish the condition: **Water Level < 1 cm**, then click **OK**.

![Completed Pump on rule](screenshots/steps/17-pump-on-rule.png)

5. The first rule now appears in the list.

![First rule saved](screenshots/steps/18-first-rule-saved.png)

6. Add the other five the same way.

| Name | Condition (WATER-LEVEL) | Action |
|---|---|---|
| Pump on | < 1 cm | PUMP Status = true |
| Pump off | >= 20 cm | PUMP Status = false |
| Drain open | > 20 cm | DRAIN-GATE Status = true |
| Drain off | <= 20 cm | DRAIN-GATE Status = false |
| Alarm on | >= 25 cm | SIREN On = true |
| Alarm off | < 25 cm | SIREN On = false |

![All six rules enabled](screenshots/steps/19-all-rules.png)

Save the Packet Tracer file, then continue with [Tests](#tests).

## Tests

Save each screenshot in `screenshots/`.

| Screenshot | Action | Expected |
|---|---|---|
| 01-dashboard.png | FARMER-PC browses `http://farm.test` | All six devices listed |
| 02-pump-on.png | Lower the water level | Pump turns on |
| 03-pump-off.png | Raise it to 20 | Pump turns off |
| 04-visitor-blocked.png | VISITOR-PC browses `http://192.168.30.10` | Times out |
| 05-visitor-internet.png | VISITOR-PC browses `http://www.example.test` | Loads |
| 06-pump-protected.png | FARMER-PC pings `192.168.20.11` | Fails |
| 07-admin-ssh.png | ADMIN-PC runs `ssh -l farmadmin 192.168.99.12` | Logs in |
| 08-manual.png | Delete "Pump on" and switch the pump from the dashboard | Pump responds |

## Folders

| Path | What's inside |
|---|---|
| `labs/` | The Packet Tracer file |
| `configs/` | Paste-ready router and switch commands |
| `logic/` | Watering rules in Python with tests (`python -m pytest logic`) |
| `docs/` | Artwork |
| `screenshots/` | Your test results |
| `configs.py`, `build_pkt.py` | Rebuild the configs and lab (`pip install packet-tracer-pkt-format`, needs `openssl`) |

## Color palette

| Swatch | Hex |
|---|---|
| <img src="docs/color-e5eafa.svg" alt="e5eafa"> | `#e5eafa` |
| <img src="docs/color-093824.svg" alt="093824"> | `#093824` |
| <img src="docs/color-78fecf.svg" alt="78fecf"> | `#78fecf` |
| <img src="docs/color-c6ccb2.svg" alt="c6ccb2"> | `#c6ccb2` |
| <img src="docs/color-bf4e30.svg" alt="bf4e30"> | `#bf4e30` |

## Troubleshooting

| Symptom | Fix |
|---|---|
| A device won't register | Check the registration server is on and the login matches |
| Dashboard won't load | Run `ipconfig` on the PC and check it got an address |
| Rules never fire | Compare your thresholds with the monitor's units |
| SSH refused | Generate the RSA key on that device |

## Limits and future ideas

One paddy, one server, wired sensors and no real weather data. Next steps: Wi-Fi sensors, a second paddy, solar power and a VPN to a remote farm.

## Credits and license

Created by **Crystelle Villanueva**. Released under the [MIT License](LICENSE).
