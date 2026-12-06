(function () {
  const root = document.getElementById('navigator-root');
  if (!root) return;

  const hospitalId = Number(root.getAttribute('data-hospital-id'));
  const startSelect = document.getElementById('nav-start-select');
  const destDeptSelect = document.getElementById('nav-dest-dept-select');
  const wheelchairToggle = document.getElementById('nav-wheelchair-toggle');
  const calculateBtn = document.getElementById('nav-calculate-btn');
  const emergencyBtn = document.getElementById('nav-emergency-btn');
  const qrInput = document.getElementById('nav-qr-input');
  const qrBtn = document.getElementById('nav-qr-btn');
  const qrFeedback = document.getElementById('nav-qr-feedback');
  const mapClickMode = document.getElementById('nav-map-click-mode');

  const floorTabs = Array.from(document.querySelectorAll('#floor-tabs .floor-tab'));
  const svgEl = document.getElementById('hospital-svg-map');
  const errorBanner = document.getElementById('route-error-banner');
  const safetyBanner = document.getElementById('route-safety-banner');
  const resultsCard = document.getElementById('route-results-card');
  const summaryHeading = document.getElementById('route-summary-heading');
  const modeBadge = document.getElementById('route-mode-badge');
  const saveFavouriteBtn = document.getElementById('save-favourite-btn');
  const metricDistance = document.getElementById('metric-distance');
  const metricTime = document.getElementById('metric-time');
  const metricFloors = document.getElementById('metric-floors');
  const stepsList = document.getElementById('route-steps-list');
  const stepPrevBtn = document.getElementById('step-prev-btn');
  const stepNextBtn = document.getElementById('step-next-btn');
  const stepLive = document.getElementById('step-live-region');

  const floorCache = {};
  let activeFloorId = floorTabs.length ? Number(floorTabs[0].getAttribute('data-floor-id')) : null;
  let currentRoute = null;
  let customDestLocationId = root.getAttribute('data-initial-dest-loc') || '';
  let activeStepIndex = 0;

  function formatDuration(seconds) {
    if (seconds < 60) return `${seconds} sec`;
    const mins = Math.floor(seconds / 60);
    const rem = seconds % 60;
    return rem ? `${mins}m ${rem}s` : `${mins} min`;
  }

  function showError(msg) {
    errorBanner.textContent = msg;
    errorBanner.hidden = false;
  }

  function clearError() {
    errorBanner.textContent = '';
    errorBanner.hidden = true;
  }

  async function loadFloorMap(floorId) {
    if (floorCache[floorId]) return floorCache[floorId];
    const data = await window.WaysaathiAPI.request(
      `/api/v1/hospitals/${hospitalId}/floors/${floorId}/map/`
    );
    floorCache[floorId] = data;
    return data;
  }

  function getActiveDestLocationId() {
    if (destDeptSelect.value) {
      const opt = destDeptSelect.options[destDeptSelect.selectedIndex];
      return opt ? opt.getAttribute('data-location-id') : null;
    }
    return customDestLocationId || null;
  }

  function updateFloorTabStates() {
    const traversedSet = new Set(
      currentRoute ? currentRoute.segments_by_floor.map((s) => s.floor_id) : []
    );
    floorTabs.forEach(function (tab) {
      const fid = Number(tab.getAttribute('data-floor-id'));
      tab.setAttribute('aria-selected', fid === activeFloorId ? 'true' : 'false');
      if (traversedSet.has(fid)) {
        tab.classList.add('has-route');
      } else {
        tab.classList.remove('has-route');
      }
    });
  }

  async function renderActiveFloor() {
    if (!activeFloorId) return;
    updateFloorTabStates();
    try {
      const mapData = await loadFloorMap(activeFloorId);
      const activeStep =
        currentRoute && currentRoute.instructions[activeStepIndex]
          ? currentRoute.instructions[activeStepIndex]
          : null;

      window.WaysaathiMapSVG.renderFloorMap(svgEl, mapData, {
        route: currentRoute,
        startId: currentRoute ? currentRoute.start_location.id : startSelect.value,
        destId: currentRoute
          ? currentRoute.destination_location.id
          : getActiveDestLocationId(),
        activeStepNodeIds: activeStep ? activeStep.node_ids : [],
        onNodeSelect: handleMapNodeClick,
      });
    } catch (err) {
      showError(err.message);
    }
  }

  function handleMapNodeClick(loc) {
    const mode = mapClickMode ? mapClickMode.value : 'destination';
    if (mode === 'start') {
      startSelect.value = String(loc.id);
      if (qrFeedback) {
        qrFeedback.textContent = `Start location selected on map: ${loc.name}`;
      }
    } else {
      // Match department if location belongs to one; otherwise store direct destination location id
      let matchedDept = false;
      Array.from(destDeptSelect.options).forEach(function (opt) {
        if (opt.getAttribute('data-location-id') === String(loc.id)) {
          destDeptSelect.value = opt.value;
          matchedDept = true;
        }
      });
      if (!matchedDept) {
        destDeptSelect.value = '';
        customDestLocationId = String(loc.id);
      } else {
        customDestLocationId = '';
      }
    }

    if (getActiveDestLocationId()) {
      calculateRoute(false);
    } else {
      renderActiveFloor();
    }
  }

  function selectStep(index, shouldSpeak = false) {
    if (!currentRoute || !currentRoute.instructions.length) return;
    const maxIdx = currentRoute.instructions.length - 1;
    activeStepIndex = Math.max(0, Math.min(index, maxIdx));

    const step = currentRoute.instructions[activeStepIndex];
    const items = stepsList.querySelectorAll('.step-item');
    items.forEach(function (item, idx) {
      if (idx === activeStepIndex) {
        item.classList.add('active');
        item.setAttribute('aria-current', 'step');
      } else {
        item.classList.remove('active');
        item.removeAttribute('aria-current');
      }
    });

    stepPrevBtn.disabled = activeStepIndex === 0;
    stepNextBtn.disabled = activeStepIndex === maxIdx;
    stepLive.textContent = `Step ${step.step_number}: ${step.instruction_text}`;

    if (step.floor_id && step.floor_id !== activeFloorId) {
      activeFloorId = step.floor_id;
    }
    renderActiveFloor();

    if (shouldSpeak && window.WaysaathiVoice) {
      window.WaysaathiVoice.speakStep(step.voice_text);
    }
  }

  function renderRouteResults(route) {
    currentRoute = route;
    activeStepIndex = 0;
    resultsCard.hidden = false;

    const destLabel = route.destination_department
      ? route.destination_department.name
      : route.destination_location.name;
    summaryHeading.textContent = `${route.start_location.name} → ${destLabel}`;

    if (saveFavouriteBtn) {
      if (route.destination_department) {
        saveFavouriteBtn.hidden = false;
        saveFavouriteBtn.disabled = false;
        saveFavouriteBtn.textContent = 'Save Department';
        saveFavouriteBtn.setAttribute('data-dept-id', String(route.destination_department.id));
      } else {
        saveFavouriteBtn.hidden = true;
      }
    }

    if (route.emergency) {
      modeBadge.className = 'badge badge-emergency';
      modeBadge.textContent = route.wheelchair
        ? 'Emergency (Wheelchair Accessible)'
        : 'Emergency Route';
    } else if (route.wheelchair) {
      modeBadge.className = 'badge badge-accessible';
      modeBadge.textContent = 'Wheelchair Accessible';
    } else {
      modeBadge.className = 'badge';
      modeBadge.textContent = 'Shortest Route';
    }

    if (route.safety_notice) {
      safetyBanner.textContent = route.safety_notice;
      safetyBanner.className = route.emergency ? 'alert alert-emergency' : 'alert alert-demo';
      safetyBanner.hidden = false;
    } else {
      safetyBanner.hidden = true;
    }

    metricDistance.textContent = `${route.total_distance_meters} m`;
    metricTime.textContent = formatDuration(route.estimated_time_seconds);
    metricFloors.textContent = route.floors_traversed.map((f) => `F${f}`).join(' → ');

    const DIRECTION_SYMBOLS = {
      straight: '↑',
      left: '←',
      right: '→',
      slight_left: '↖',
      slight_right: '↗',
      u_turn: '↩',
      elevator_up: 'Lift ↑',
      elevator_down: 'Lift ↓',
      ramp: 'Ramp',
      stairs: 'Stairs',
      arrive: '★',
    };

    stepsList.innerHTML = '';
    route.instructions.forEach(function (step, idx) {
      const li = document.createElement('li');
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'step-item';

      const num = document.createElement('span');
      num.className = 'step-num';
      num.textContent = String(step.step_number);

      const body = document.createElement('span');
      const iconText = DIRECTION_SYMBOLS[step.direction_icon] || '•';
      const title = document.createElement('strong');
      title.textContent = `[${iconText}] ${step.instruction_text}`;
      const meta = document.createElement('div');
      meta.style.fontSize = '0.86rem';
      meta.style.color = 'var(--text-navy-muted)';
      meta.textContent = `Floor ${step.floor_number} (${step.floor_name})${step.distance_meters ? ` • ${step.distance_meters} m` : ''}`;

      body.appendChild(title);
      body.appendChild(meta);
      btn.appendChild(num);
      btn.appendChild(body);
      btn.addEventListener('click', function () {
        selectStep(idx, true);
      });

      li.appendChild(btn);
      stepsList.appendChild(li);
    });

    activeFloorId = route.start_location.floor_id;
    selectStep(0, false);

    if (window.WaysaathiVoice && window.WaysaathiVoice.onRouteUpdated) {
      window.WaysaathiVoice.onRouteUpdated(route);
    }
  }

  async function calculateRoute(isEmergency) {
    clearError();
    const startId = Number(startSelect.value);
    const wheelchair = Boolean(wheelchairToggle.checked);

    if (!startId) {
      showError('Please select your current starting location.');
      return;
    }

    try {
      let data;
      if (isEmergency) {
        data = await window.WaysaathiAPI.request('/api/v1/navigation/emergency/', {
          method: 'POST',
          body: {
            hospital_id: hospitalId,
            start_location_id: startId,
            wheelchair,
          },
        });
      } else {
        const body = {
          hospital_id: hospitalId,
          start_location_id: startId,
          wheelchair,
        };
        if (destDeptSelect.value) {
          body.destination_department_id = Number(destDeptSelect.value);
        } else if (customDestLocationId) {
          body.destination_location_id = Number(customDestLocationId);
        } else {
          showError('Please choose a destination department or click one on the map.');
          return;
        }
        data = await window.WaysaathiAPI.request('/api/v1/navigation/route/', {
          method: 'POST',
          body,
        });
      }
      renderRouteResults(data);
    } catch (err) {
      currentRoute = null;
      resultsCard.hidden = true;
      showError(err.message);
      renderActiveFloor();
    }
  }

  floorTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      activeFloorId = Number(tab.getAttribute('data-floor-id'));
      renderActiveFloor();
    });
  });

  calculateBtn.addEventListener('click', function () {
    calculateRoute(false);
  });

  emergencyBtn.addEventListener('click', function () {
    calculateRoute(true);
  });

  wheelchairToggle.addEventListener('change', function () {
    if (currentRoute) {
      calculateRoute(Boolean(currentRoute.emergency));
    }
  });

  destDeptSelect.addEventListener('change', function () {
    if (destDeptSelect.value) {
      customDestLocationId = '';
    }
  });

  if (qrBtn && qrInput) {
    qrBtn.addEventListener('click', async function () {
      const token = qrInput.value.trim();
      if (!token) return;
      qrFeedback.textContent = 'Resolving QR code...';
      try {
        const res = await window.WaysaathiAPI.request(
          `/api/v1/locations/qr/${encodeURIComponent(token)}/`
        );
        startSelect.value = String(res.location.id);
        activeFloorId = res.location.floor_id;
        qrFeedback.textContent = `Start set to ${res.location.name} (Floor ${res.location.floor_number}).`;
        renderActiveFloor();
      } catch (err) {
        qrFeedback.textContent = err.message;
      }
    });
  }

  stepPrevBtn.addEventListener('click', function () {
    selectStep(activeStepIndex - 1, true);
  });

  stepNextBtn.addEventListener('click', function () {
    selectStep(activeStepIndex + 1, true);
  });

  if (saveFavouriteBtn) {
    saveFavouriteBtn.addEventListener('click', async function () {
      const deptId = saveFavouriteBtn.getAttribute('data-dept-id');
      if (!deptId) return;
      try {
        await window.WaysaathiAPI.request('/api/v1/favourites/', {
          method: 'POST',
          body: { department: Number(deptId) },
        });
        saveFavouriteBtn.textContent = 'Saved to Favourites';
        saveFavouriteBtn.disabled = true;
      } catch (err) {
        if (err.status === 401 || err.status === 403) {
          window.location.href = `/accounts/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
        } else {
          showError(err.message);
        }
      }
    });
  }

  stepsList.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowRight') {
      ev.preventDefault();
      selectStep(activeStepIndex + 1, true);
    } else if (ev.key === 'ArrowUp' || ev.key === 'ArrowLeft') {
      ev.preventDefault();
      selectStep(activeStepIndex - 1, true);
    }
  });

  // Expose step controls cleanly for Phase 5 voice integration
  window.WaysaathiNavigator = {
    getCurrentRoute: () => currentRoute,
    getActiveStepIndex: () => activeStepIndex,
    selectStep,
  };

  // Boot initial state
  const initEmergency = root.getAttribute('data-initial-emergency') === 'true';
  const initDestDept = root.getAttribute('data-initial-dest-dept');
  const initDestLoc = root.getAttribute('data-initial-dest-loc');
  if (initEmergency) {
    calculateRoute(true);
  } else if (initDestDept || initDestLoc) {
    calculateRoute(false);
  } else {
    renderActiveFloor();
  }
})();
