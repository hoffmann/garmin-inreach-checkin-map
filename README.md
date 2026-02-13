# Leaflet Check-in Plugin

A Leaflet plugin that displays GPS check-in positions on a map with an interactive sidebar.

You can checkout a live demo at <https://hoffmann.github.io/garmin-inreach-checkin-map/html/map.html>

## Files

- `html/leaflet-checkin.js` — Leaflet plugin
- `html/leaflet-checkin.css` — Sidebar styles
- `html/map.html` — Example usage
- `html/positions.json` — Example data
- `imap_mail_poll.py` — IMAP poller that extracts positions from Garmin inReach emails
- `test_imap_mail_poll.py` — Tests for the IMAP poller

## Usage

```html
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<link rel="stylesheet" href="leaflet-checkin.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="leaflet-checkin.js"></script>
```

Add a map container and a sidebar element to your HTML:

```html
<div id="map"></div>
<div class="leaflet-checkin-sidebar" id="sidebar"></div>
```

Initialize the plugin:

```js
var map = L.map('map');

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '&copy; OpenStreetMap contributors'
}).addTo(map);

L.control.checkin({
  sidebarId: 'sidebar',
  dataUrl: 'positions.json'
}).addTo(map);
```

## Data Format

The plugin expects a JSON array of position objects:

```json
[
  {
    "timestamp": "2026-02-13T05:30:00Z",
    "lat": 27.8452,
    "lon": 86.9185
  },
  {
    "timestamp": "2026-02-13T10:15:00Z",
    "lat": 27.8563,
    "lon": 86.9278,
    "msg": "Reached the pass.",
    "url": "https://example.com"
  }
]
```

| Field       | Required | Description                        |
|-------------|----------|------------------------------------|
| `timestamp` | yes      | ISO 8601 timestamp                 |
| `lat`       | yes      | Latitude                           |
| `lon`       | yes      | Longitude                          |
| `msg`       | no       | Message shown as tooltip and in sidebar |
| `url`       | no       | Link displayed in the sidebar entry |

## Options

| Option             | Default          | Description                                      |
|--------------------|------------------|--------------------------------------------------|
| `sidebarId`        | `'sidebar'`      | ID of the sidebar DOM element                    |
| `dataUrl`          | `'positions.json'` | URL to the JSON data file                      |
| `locale`           | `'de-DE'`        | Locale for timestamp formatting                  |
| `tooltipMinZoom`   | `13`             | Minimum zoom level to show all message tooltips  |
| `selectZoom`       | `13`             | Zoom level when selecting an entry               |
| `markerStyle`      | grey circle      | `L.circleMarker` path options for normal markers |
| `activeMarkerStyle`| blue circle      | `L.circleMarker` path options for selected marker|

## Behavior

- The map auto-fits bounds to all markers on load
- The newest entry is selected by default
- The newest entry with a message always shows its tooltip regardless of zoom level
- Other message tooltips only appear at zoom level >= `tooltipMinZoom`
- Clicking a sidebar entry pans/zooms to the marker and highlights it
- Clicking a marker on the map highlights the corresponding sidebar entry

## IMAP Mail Poller

`imap_mail_poll.py` connects to an IMAP server and searches the inbox for Garmin inReach notification emails. It extracts GPS positions and messages, then merges them into `html/positions.json`.

### Setup

The script uses only the Python standard library — no external dependencies required.

Set the following environment variables:

| Variable        | Description              |
|-----------------|--------------------------|
| `IMAP_HOST`     | IMAP server hostname     |
| `IMAP_USER`     | IMAP username            |
| `IMAP_PASSWORD`  | IMAP password            |

### Running

```bash
export IMAP_HOST=mail.example.com
export IMAP_USER=user@example.com
export IMAP_PASSWORD=secret
python3 imap_mail_poll.py
```

### How it works

1. Connects to the IMAP server via SSL
2. Searches the inbox for emails from `no.reply.inreach@garmin.com` or with "inReach message" in the subject
3. Parses each email to extract:
   - The message text (first line of the body)
   - GPS coordinates (`Lat ... Lon ...`)
   - The inReach link URL
4. Loads existing `html/positions.json` (or starts with an empty list)
5. Appends only new entries (deduplicated by timestamp), preserving existing data
6. Sorts all entries by timestamp and writes back to `html/positions.json`

### Tests

```bash
uv run --with pytest pytest test_imap_mail_poll.py -v
```
