L.Control.Checkin = L.Control.extend({
  options: {
    position: 'topright',
    sidebarId: 'sidebar',
    dataUrl: 'positions.json',
    locale: 'de-DE',
    tooltipMinZoom: 13,
    selectZoom: 13,
    markerStyle: {
      radius: 7,
      fillColor: '#8b949e',
      color: '#fff',
      weight: 2,
      fillOpacity: 0.8
    },
    activeMarkerStyle: {
      radius: 11,
      fillColor: '#0969da',
      color: '#fff',
      weight: 3,
      fillOpacity: 1
    }
  },

  initialize: function (options) {
    L.Util.setOptions(this, options);
    this._markers = [];
    this._indexMap = [];
    this._activeMarkerIdx = null;
    this._activeEntryIdx = null;
    this._sorted = [];
  },

  onAdd: function (map) {
    // Create a hidden dummy container (the sidebar lives outside the map)
    this._container = L.DomUtil.create('div');
    this._container.style.display = 'none';

    this._sidebar = document.getElementById(this.options.sidebarId);
    this._loadData(map);

    return this._container;
  },

  onRemove: function () {
    if (this._sidebar) {
      this._sidebar.innerHTML = '';
    }
    this._markers.forEach(function (m) { m.remove(); });
    this._markers = [];
  },

  _loadData: function (map) {
    var self = this;

    fetch(this.options.dataUrl)
      .then(function (r) { return r.json(); })
      .then(function (positions) {
        self._positions = positions;
        self._sorted = positions
          .map(function (p, i) { return Object.assign({}, p, { originalIndex: i }); })
          .sort(function (a, b) { return new Date(b.timestamp) - new Date(a.timestamp); });

        var newestWithMsg = self._sorted.find(function (s) { return s.msg; });
        self._newestMsgIdx = newestWithMsg ? newestWithMsg.originalIndex : null;

        self._createMarkers(map);
        self._buildSidebar(map);

        var bounds = L.latLngBounds(positions.map(function (p) { return [p.lat, p.lon]; }));
        map.fitBounds(bounds, { padding: [30, 30] });

        self._select(0);

        map.on('zoomend', function () { self._updateTooltipVisibility(map); });
        map.whenReady(function () { self._updateTooltipVisibility(map); });
      });
  },

  _createMarkers: function (map) {
    var self = this;

    this._positions.forEach(function (pos, i) {
      var marker = L.circleMarker([pos.lat, pos.lon], self.options.markerStyle).addTo(map);

      if (pos.msg) {
        marker.bindTooltip(pos.msg, { permanent: true, direction: 'top', offset: [0, -10] });
      }

      marker.on('click', function () {
        var sidebarIdx = self._sorted.findIndex(function (s) { return s.originalIndex === i; });
        self._select(sidebarIdx);
      });

      self._markers.push(marker);
    });
  },

  _buildSidebar: function (map) {
    var self = this;

    this._sorted.forEach(function (pos, sidebarIdx) {
      self._indexMap.push(pos.originalIndex);

      var entry = document.createElement('div');
      entry.className = 'leaflet-checkin-entry';

      var html = '<div class="leaflet-checkin-timestamp">' + self._formatTimestamp(pos.timestamp) + '</div>';
      if (pos.msg) {
        html += '<div class="leaflet-checkin-message">' + pos.msg + '</div>';
      }
      if (pos.url) {
        html += '<div class="leaflet-checkin-link"><a href="' + pos.url + '" target="_blank">' + pos.url + '</a></div>';
      }
      html += '<div class="leaflet-checkin-coords">Lat: ' + pos.lat.toFixed(4) + ' Lon: ' + pos.lon.toFixed(4) + '</div>';

      entry.innerHTML = html;
      entry.addEventListener('click', function () { self._select(sidebarIdx); });
      self._sidebar.appendChild(entry);
    });
  },

  _select: function (sidebarIdx) {
    var map = this._map;

    if (this._activeMarkerIdx !== null) {
      this._markers[this._activeMarkerIdx].setStyle(this.options.markerStyle);
    }
    if (this._activeEntryIdx !== null) {
      var prev = this._sidebar.querySelectorAll('.leaflet-checkin-entry')[this._activeEntryIdx];
      if (prev) prev.classList.remove('active');
    }

    var markerIdx = this._indexMap[sidebarIdx];
    var marker = this._markers[markerIdx];
    marker.setStyle(this.options.activeMarkerStyle);
    marker.bringToFront();
    map.setView(marker.getLatLng(), this.options.selectZoom);

    var entry = this._sidebar.querySelectorAll('.leaflet-checkin-entry')[sidebarIdx];
    if (entry) entry.classList.add('active');

    this._activeMarkerIdx = markerIdx;
    this._activeEntryIdx = sidebarIdx;
  },

  _updateTooltipVisibility: function (map) {
    var self = this;
    var zoom = map.getZoom();

    this._positions.forEach(function (pos, i) {
      if (!pos.msg) return;
      var marker = self._markers[i];
      if (i === self._newestMsgIdx) {
        if (!marker.isTooltipOpen()) marker.openTooltip();
      } else if (zoom >= self.options.tooltipMinZoom) {
        if (!marker.isTooltipOpen()) marker.openTooltip();
      } else {
        if (marker.isTooltipOpen()) marker.closeTooltip();
      }
    });
  },

  _formatTimestamp: function (ts) {
    var d = new Date(ts);
    return d.toLocaleDateString(this.options.locale, {
      year: 'numeric', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit', hour12: false
    });
  }
});

L.control.checkin = function (options) {
  return new L.Control.Checkin(options);
};
