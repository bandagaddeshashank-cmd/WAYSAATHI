/**
 * Interactive SVG Floor Map renderer for WAYSAATHI.
 */
window.WaysaathiMapSVG = (function () {
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const ROOM_TONES = {
    clinical: { fill: '#e8f1fb', stroke: '#93bce8' },
    diagnostic: { fill: '#ecfdf5', stroke: '#86efac' },
    emergency: { fill: '#fef2f2', stroke: '#fca5a5' },
    support: { fill: '#f1f5f9', stroke: '#cbd5e1' },
    amenity: { fill: '#f0fdfa', stroke: '#99f6e4' },
    accessible: { fill: '#e7f6ee', stroke: '#5bb98b' },
    neutral: { fill: '#f3f4f6', stroke: '#cbd5e1' },
  };

  function el(tag, attrs = {}, text = null) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach(function (k) {
      node.setAttribute(k, String(attrs[k]));
    });
    if (text !== null) {
      node.textContent = text;
    }
    return node;
  }

  function nodeColor(loc, isStart, isDest) {
    if (isStart) return '#197a4b';
    if (isDest) return '#b91c1c';
    if (loc.node_type === 'ELEVATOR' || loc.node_type === 'RAMP') return '#0f766e';
    if (loc.node_type === 'STAIRS') return '#64748b';
    if (loc.node_type === 'CORRIDOR') return '#94a3b8';
    return '#175aa6';
  }

  function nodeShortTag(loc, isStart, isDest) {
    if (isStart) return 'A';
    if (isDest) return 'B';
    if (loc.node_type === 'ELEVATOR') return 'L';
    if (loc.node_type === 'RAMP') return 'R';
    if (loc.node_type === 'STAIRS') return 'S';
    if (loc.node_type === 'ENTRANCE') return 'E';
    return '';
  }

  function renderFloorMap(svgEl, mapPayload, options = {}) {
    const floor = mapPayload.floor;
    const locations = mapPayload.locations || [];
    const connections = mapPayload.connections || [];
    const route = options.route || null;
    const activeStepNodeIds = new Set(options.activeStepNodeIds || []);
    const startId = options.startId ? Number(options.startId) : null;
    const destId = options.destId ? Number(options.destId) : null;
    const onNodeSelect = options.onNodeSelect || null;

    svgEl.innerHTML = '';
    svgEl.setAttribute('viewBox', `0 0 ${floor.svg_width} ${floor.svg_height}`);
    svgEl.setAttribute(
      'aria-label',
      `Floor ${floor.floor_number} (${floor.name}) indoor map`
    );

    // Subtle background grid
    svgEl.appendChild(
      el('rect', {
        x: 0,
        y: 0,
        width: floor.svg_width,
        height: floor.svg_height,
        fill: '#f9fcff',
      })
    );

    const layout = floor.layout_json || {};

    // Corridors background layer
    (layout.corridors || []).forEach(function (cor) {
      svgEl.appendChild(
        el('rect', {
          x: cor.x,
          y: cor.y,
          width: cor.w,
          height: cor.h,
          rx: 6,
          fill: '#e6eff9',
          stroke: '#cfe0f3',
          'stroke-width': 1.5,
        })
      );
      if (cor.label) {
        svgEl.appendChild(
          el(
            'text',
            {
              x: cor.x + cor.w / 2,
              y: cor.y + cor.h / 2 + 5,
              'text-anchor': 'middle',
              fill: '#5b789b',
              'font-size': 12,
              'font-weight': 600,
            },
            cor.label
          )
        );
      }
    });

    // Architectural rooms layer
    (layout.rooms || []).forEach(function (room) {
      const tone = ROOM_TONES[room.tone] || ROOM_TONES.support;
      svgEl.appendChild(
        el('rect', {
          x: room.x,
          y: room.y,
          width: room.w,
          height: room.h,
          rx: 10,
          fill: tone.fill,
          stroke: tone.stroke,
          'stroke-width': 2,
        })
      );
      if (room.label) {
        svgEl.appendChild(
          el(
            'text',
            {
              x: room.x + room.w / 2,
              y: room.y + 22,
              'text-anchor': 'middle',
              fill: '#0b2545',
              'font-size': 13,
              'font-weight': 700,
            },
            room.label
          )
        );
      }
    });

    // Map node index for connection lines
    const locById = {};
    locations.forEach(function (loc) {
      locById[loc.id] = loc;
    });

    // Graph edges layer
    connections.forEach(function (conn) {
      const s = locById[conn.source_id];
      const d = locById[conn.destination_id];
      if (!s || !d) return;
      svgEl.appendChild(
        el('line', {
          x1: s.x,
          y1: s.y,
          x2: d.x,
          y2: d.y,
          stroke: conn.is_wheelchair_accessible ? '#9ab9de' : '#cbd5e1',
          'stroke-width': 2.5,
          'stroke-dasharray': conn.is_wheelchair_accessible ? 'none' : '5,5',
        })
      );
    });

    // Calculated route segments on this floor
    if (route && Array.isArray(route.segments_by_floor)) {
      const routeColor = route.emergency
        ? '#b91c1c'
        : route.wheelchair
          ? '#197a4b'
          : '#175aa6';

      route.segments_by_floor.forEach(function (seg) {
        if (seg.floor_id !== floor.id || seg.points.length < 2) return;
        const ptsAttr = seg.points.map((p) => `${p[0]},${p[1]}`).join(' ');
        svgEl.appendChild(
          el('polyline', {
            points: ptsAttr,
            fill: 'none',
            stroke: '#ffffff',
            'stroke-width': 10,
            'stroke-linecap': 'round',
            'stroke-linejoin': 'round',
            opacity: 0.9,
          })
        );
        svgEl.appendChild(
          el('polyline', {
            points: ptsAttr,
            fill: 'none',
            stroke: routeColor,
            'stroke-width': 6,
            'stroke-linecap': 'round',
            'stroke-linejoin': 'round',
          })
        );
      });
    }

    // Highlight active step nodes if stepping through instructions
    if (activeStepNodeIds.size > 0) {
      const stepCoords = [];
      locations.forEach(function (loc) {
        if (activeStepNodeIds.has(loc.id)) {
          stepCoords.push(loc);
          svgEl.appendChild(
            el('circle', {
              cx: loc.x,
              cy: loc.y,
              r: 22,
              fill: 'rgba(23, 90, 166, 0.16)',
              stroke: '#175aa6',
              'stroke-width': 2.5,
            })
          );
        }
      });
    }

    // Interactive Location Nodes
    locations.forEach(function (loc) {
      const isStart = startId === loc.id;
      const isDest = destId === loc.id;
      const isCorridor = loc.node_type === 'CORRIDOR';
      const radius = isStart || isDest ? 16 : isCorridor ? 7 : 13;
      const fill = nodeColor(loc, isStart, isDest);

      const g = el('g', {
        class: 'svg-node-group',
        tabindex: '0',
        role: 'button',
        'aria-label': `${loc.name} (${loc.node_type_display})${loc.is_wheelchair_accessible ? ', wheelchair accessible' : ', stairs / non-accessible'}`,
      });

      g.appendChild(
        el('circle', {
          cx: loc.x,
          cy: loc.y,
          r: radius,
          fill: fill,
          stroke: '#ffffff',
          'stroke-width': 2.5,
        })
      );

      const tag = nodeShortTag(loc, isStart, isDest);
      if (tag) {
        g.appendChild(
          el(
            'text',
            {
              x: loc.x,
              y: loc.y + 4,
              'text-anchor': 'middle',
              fill: '#ffffff',
              'font-size': 11,
              'font-weight': 800,
            },
            tag
          )
        );
      }

      if (!isCorridor || isStart || isDest) {
        g.appendChild(
          el(
            'text',
            {
              x: loc.x,
              y: loc.y + radius + 15,
              'text-anchor': 'middle',
              fill: '#0b2545',
              'font-size': 11.5,
              'font-weight': isStart || isDest ? 800 : 600,
            },
            isStart ? `START: ${loc.name}` : isDest ? `DEST: ${loc.name}` : loc.name
          )
        );
      }

      if (onNodeSelect) {
        g.addEventListener('click', function () {
          onNodeSelect(loc);
        });
        g.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            onNodeSelect(loc);
          }
        });
      }

      svgEl.appendChild(g);
    });
  }

  return { renderFloorMap };
})();
