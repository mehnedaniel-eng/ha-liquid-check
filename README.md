# Liquid-Check for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/mehnedaniel-eng/ha-liquid-check/actions/workflows/validate.yml/badge.svg)](https://github.com/mehnedaniel-eng/ha-liquid-check/actions/workflows/validate.yml)

Local integration for the **Liquid-Check** level sensor by SI-Elektronik GmbH
(cisterns, rain water and oil tanks). Polls the device's local HTTP API – no cloud.
Includes its own dashboard card with a tank graphic and a measurement button.

![Liquid-Check card – cistern, cylinder and rectangular tank](https://raw.githubusercontent.com/mehnedaniel-eng/ha-liquid-check/main/docs/images/card-light.png)

## Features

| Entity | Type | Default |
|---|---|---|
| Level (m) | sensor | enabled |
| Content (L) | sensor | enabled |
| Fill level (%) | sensor | only if *Maximum tank content* is set in the options, or tank geometry is set on the device |
| Last measurement | timestamp | enabled |
| Pump runs / Pump runtime (internal measuring pump) | diagnostic sensor (total increasing) | enabled |
| Start measurement | button | enabled |
| Device error | binary sensor (diagnostic) | enabled |
| Raw level, raw content, error code, Wi-Fi signal, last restart | diagnostic sensors | disabled |

Also included: UI setup, DHCP discovery (hostname `liquid-check*`), automatic IP
update on rediscovery, reconfigure flow, diagnostics download, German and English
translations.

## Dashboard card

| Dark theme | Measurement running |
|---|---|
| ![Dark theme](https://raw.githubusercontent.com/mehnedaniel-eng/ha-liquid-check/main/docs/images/card-dark.png) | ![Measurement running](https://raw.githubusercontent.com/mehnedaniel-eng/ha-liquid-check/main/docs/images/card-measuring.png) |

*Screenshots show example data.*

The integration ships its own card – no manual resource entry needed. After
installing/updating, reload the browser once, then *Add card → Liquid-Check*.

```yaml
type: custom:liquid-check-card
device: <device id>          # picked in the visual editor
shape: cistern               # cistern | cylinder | rectangle
low_threshold: 20            # % – red at or below
warning_threshold: 40        # % – orange at or below
animation: true              # wave animation (off with "reduce motion")
show_last_measurement: true
# optional overrides: fill_level_entity, content_entity, level_entity,
# last_measurement_entity, button_entity
```

Shows the tank filled by the *Fill level* sensor, content in liters, level in
centimeters, the time since the last measurement and a *Start measurement*
button that shows progress until new values arrive. The fill level requires
*Maximum tank content* in the integration options.

## Supported devices

Tested with Liquid-Check hardware `C5`, firmware `1.91`. Other firmware versions
should work as long as `/infos.json` keeps the same structure.

## Installation

### HACS
1. HACS → ⋮ → *Custom repositories* → add `https://github.com/mehnedaniel-eng/ha-liquid-check`, category *Integration*.
2. Install **Liquid-Check**, restart Home Assistant.
3. *Settings → Devices & services → Add integration → Liquid-Check*.

### Manual
Copy `custom_components/liquid_check` into `<config>/custom_components/` and restart.

## Configuration

| Parameter | Where | Description |
|---|---|---|
| Host | setup / reconfigure | IP address or hostname of the device |
| Maximum tank content | options | Usable volume in liters; enables the fill level sensor |

## Data updates

The device is polled every 60 s. Polling does **not** trigger a new measurement;
the device measures on its own schedule (set on the device). Press
*Start measurement* to measure now – the integration refreshes 20 s later.
For a different polling interval, disable *polling for updates* in the
integration's system options and call `homeassistant.update_entity` from an
automation.

## Example: daily measurement and low-level notification

```yaml
triggers:
  - trigger: time
    at: "06:00:00"
actions:
  - action: button.press
    target:
      entity_id: button.liquid_check_start_measurement
```

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.liquid_check_content
    below: 500
actions:
  - action: notify.notify
    data:
      message: "Cistern below 500 L"
```

## Known limitations

- The local API is not officially documented; field meanings were derived from device responses.
- Pump runs/runtime refer to the device's internal measuring pump (one run per active measurement); the counters are not documented by the manufacturer.
- No authentication support (the device's local API has none).

## Troubleshooting

- *Failed to connect*: open `http://<ip>/infos.json` in a browser from the HA network/VLAN.
- Download diagnostics from the device page; secrets, IP and MAC addresses are redacted.

## Removal

*Settings → Devices & services → Liquid-Check → ⋮ → Delete*, then remove it in HACS.

## Development

```bash
pip install -r requirements_test.txt ruff
pytest
```

## Publishing checklist (HACS default store)

1. Make sure `manifest.json` and `README.md` point to your GitHub user.
2. GitHub repo settings: description, topics (e.g. `home-assistant`, `hacs`, `hacs-integration`, `liquid-check`), issues enabled.
3. Push; the *Validate* workflow (hassfest, HACS action, tests) must be green.
4. Publish a release `v1.0.0` (the *Release* workflow attaches `liquid_check.zip`).
5. Open a PR to `hacs/default` adding the repo to the `integration` list (alphabetically sorted).
