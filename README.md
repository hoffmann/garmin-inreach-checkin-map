# Leaflet Check-in Plugin

A Leaflet plugin that displays GPS check-in positions on a map with an interactive sidebar.

You can checkout a live demo at <https://hoffmann.github.io/garmin-inreach-checkin-map/html/map.html>

## Files

- `leaflet-checkin.js` — Leaflet plugin
- `leaflet-checkin.css` — Sidebar styles
- `map.html` — Example usage
- `positions.json` — Example data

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
