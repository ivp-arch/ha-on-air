# On Air

Home Assistant integration that shows what is on Italian TV **now** and **tonight**, for digital terrestrial (DTT) and Sky/NOW linear channels, from free XMLTV guides.

One sensor per selected channel: the state is the programme on air; the attributes carry the next programme and the evening schedule. It includes its own Lovelace card, `custom:on-air-card` (see [Dashboard card](#dashboard-card)).

> On demand catalogues (Netflix, Prime Video, Disney+, NOW on demand) have no schedule and are out of scope.

## How it works

- Downloads two free guides every 12 hours: [open-epg.com](https://www.open-epg.com/) (more specific titles) and [iptv-epg.org](https://iptv-epg.org/) (categories, longer horizon). They are merged per channel: open-epg gives the titles, iptv-epg fills the gaps and adds categories.
- If a source fails, its last good data is kept and the other source still updates.
- Sensors do not poll: each one updates at the next programme change and at 06:00, when "tonight" moves to the new day.
- Parsing runs outside the event loop and keeps only the selected channels.

These are third-party guides, free and unofficial: they can change address, format or coverage at any time. Both URLs can be changed in the options.

## Installation

### Home Assistant Marketplace (2026.11 or later)
1. Settings → Marketplace → menu (⋮) → **Add from link** (requires connecting a GitHub account)
2. Enter `ivp-arch/ha-on-air`; if asked, choose the **Integration** type
3. Install "On Air" and restart Home Assistant

The dashboard card is included.

**Upgrading from 0.1.x with the separate card.** Up to 0.1.x the card was a separate download (`ivp-arch/ha-on-air-card`). After updating to 0.2.0, uninstall "On Air Card" from the Marketplace (or HACS) and, if it remains, delete its resource from Settings → Dashboards → menu (⋮) → Resources, then reload the page clearing the browser cache (the old card may still be cached). Your dashboards keep working with the same card configuration. Until then the integration shows a notice in Settings → Repairs.

### HACS (Home Assistant 2026.10)
HACS → Integrations → menu (⋮) → Custom repositories → add this repo's URL, category "Integration". Install and restart Home Assistant.

### Manual
Copy `custom_components/on_air` (including its `www` folder) into the `custom_components` folder of your Home Assistant configuration and restart Home Assistant.

## Configuration

Settings → Devices & services → Add integration → **On Air**.

1. **Guide sources**: both URLs are pre-filled; leave one empty to skip that source.
2. **Channels**: the main channels are preselected (Rai 1–3, Rete 4, Canale 5, Italia 1, Sky Uno, Sky Atlantic, Sky Serie, Sky Cinema Uno, Sky Sport Uno). Add single channels from the full list, or whole groups (Rai, Mediaset, Sky Cinema, Sky Sport, Sky entertainment); groups skip the +1 and +24 versions.

Options: sources, channels, groups and the "tonight" window (default 20:00–00:00).

## Entities

`sensor.on_air_<channel>` (e.g. `sensor.on_air_rai_1`), all under the "On Air" service device.

- State: title on air; `unknown` when the guide has nothing for the current time.
- Attributes: `now`, `next`, `tonight`, `tonight_window`, `updated_at`, `sources`, `channel_name`, `contract_version`. Full description in [docs/attributes-contract.md](docs/attributes-contract.md).

`next`, `tonight` and `tonight_window` are not stored in the recorder database.

## Dashboard card

The integration includes its own Lovelace card, `custom:on-air-card`. There is nothing to install or register: the integration serves the card itself (`/on_air/on-air-card.js`) and adds it to the dashboard resources when it starts, updating it with each new version. If you manage resources in YAML, the card is loaded as a frontend module instead. Edit a dashboard → Add card → **On Air Card**.

| Now (light theme) | Tonight (dark theme) |
|---|---|
| ![Now view, light theme](https://raw.githubusercontent.com/ivp-arch/ha-on-air/main/docs/screenshot-now-light.png) | ![Tonight view, dark theme, one channel open](https://raw.githubusercontent.com/ivp-arch/ha-on-air/main/docs/screenshot-tonight-dark.png) |

- **Adesso (now):** for each channel the programme on air, its category and time, and what comes next.
- **Stasera (tonight):** the evening window (default 20:00–00:00); open a channel to see its whole evening, with the programme on air marked.
- Follows the Home Assistant theme (light and dark). No channel logos, no external fonts or resources.
- The card shows only what the integration provides (attribute contract v1); it computes nothing itself. The interface is in Italian.

### Card options

| Option | Default | Meaning |
|---|---|---|
| `title` | `Guida TV` | Card title |
| `entities` | all On Air channels | Channel sensors to show, in this order. Empty or missing: every visible On Air sensor (hidden ones are left out), sorted by name; a channel the integration has no data for shows as unavailable |
| `view` | `now` | View shown first: `now` or `tonight` |
| `show_category` | `true` | Show the programme category |

All options are available in the visual editor.

```yaml
type: custom:on-air-card
title: Stasera in TV
view: tonight
entities:
  - sensor.on_air_rai_1
  - sensor.on_air_canale_5
  - sensor.on_air_sky_cinema_uno
```

### Theming

Colours come from CSS variables that default to the Home Assistant theme and can be overridden from a theme or card-mod: `--oa-bg`, `--oa-text`, `--oa-muted`, `--oa-divider`, `--oa-accent`.

### Accessibility

Real buttons for every control, `aria-pressed` on the view switch, `aria-expanded`/`aria-controls` on the channels of the tonight view, 44 px touch targets, visible keyboard focus, text contrast of at least 4.5:1 measured in the default light and dark themes.

## Development

```bash
pip install -r requirements_test.txt   # Python 3.14
pytest

npm ci                                 # card tests (Node 22)
npx playwright install chromium        # once
npm test
```

Tests use XMLTV fixtures and mocked HTTP: no network needed. The card has no build step: `custom_components/on_air/www/on-air-card.js` is the source; `package.json` only holds the test tooling (`tests/card/`). See [CLAUDE.md](CLAUDE.md) for the project rules.

## License

MIT
