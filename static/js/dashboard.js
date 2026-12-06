(function () {
  // Prevent viewing stale dashboard snapshots via browser back/forward cache after logout.
  window.addEventListener('pageshow', function (event) {
    if (event.persisted) {
      window.location.reload();
    }
  });

  const root = document.getElementById('admin-dashboard-root');
  if (!root) return;

  const hospitalId = Number(root.getAttribute('data-hospital-id'));
  const alertBox = document.getElementById('admin-alert');
  const statusSelect = document.getElementById('admin-data-status');
  const healthBtn = document.getElementById('refresh-health-btn');
  const healthSummary = document.getElementById('health-summary');

  const locFloorSelect = document.getElementById('loc-floor');
  const locXInput = document.getElementById('loc-x');
  const locYInput = document.getElementById('loc-y');
  const pickerSvg = document.getElementById('admin-picker-svg');

  function showAlert(msg, isError = false) {
    alertBox.textContent = msg;
    alertBox.className = isError ? 'alert alert-emergency' : 'alert alert-accessible';
    alertBox.hidden = false;
  }

  async function renderPickerFloor() {
    if (!pickerSvg || !locFloorSelect || !locFloorSelect.value) return;
    try {
      const data = await window.WaysaathiAPI.request(
        `/api/v1/hospitals/${hospitalId}/floors/${locFloorSelect.value}/map/`
      );
      window.WaysaathiMapSVG.renderFloorMap(pickerSvg, data, {});
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function refreshHealthSummary() {
    if (!healthSummary) return;
    try {
      const h = await window.WaysaathiAPI.request(
        `/api/v1/admin/hospitals/${hospitalId}/health/`
      );
      healthSummary.innerHTML = '';
      const box = document.createElement('div');
      box.className = h.healthy ? 'alert alert-accessible' : 'alert alert-emergency';
      box.style.marginBottom = '0';
      box.textContent = h.healthy
        ? `Healthy Graph: ${h.total_active_nodes} active nodes and ${h.total_active_departments} active departments are reachable (including wheelchair paths) from ${h.anchor_location}.`
        : `${h.issues_count} issue(s) found — Unmapped depts: ${h.unmapped_departments.length}, Isolated nodes: ${h.isolated_nodes.length}, Wheelchair unreachable depts: ${h.wheelchair_unreachable_departments.length}.`;
      healthSummary.appendChild(box);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function appendLocationOption(selectEl, loc, label) {
    if (!selectEl) return;
    const opt = document.createElement('option');
    opt.value = String(loc.id);
    opt.textContent = label;
    selectEl.appendChild(opt);
  }

  if (pickerSvg) {
    pickerSvg.addEventListener('click', function (ev) {
      const pt = pickerSvg.createSVGPoint();
      pt.x = ev.clientX;
      pt.y = ev.clientY;
      const ctm = pickerSvg.getScreenCTM();
      if (!ctm) return;
      const svgPt = pt.matrixTransform(ctm.inverse());
      locXInput.value = String(Math.max(0, Math.round(svgPt.x)));
      locYInput.value = String(Math.max(0, Math.round(svgPt.y)));
    });
  }

  if (locFloorSelect) {
    locFloorSelect.addEventListener('change', renderPickerFloor);
    renderPickerFloor();
  }

  if (statusSelect) {
    statusSelect.addEventListener('change', async function () {
      try {
        const updated = await window.WaysaathiAPI.request(`/api/v1/admin/hospitals/${hospitalId}/`, {
          method: 'PATCH',
          body: { data_status: statusSelect.value },
        });
        const stripBadge = document.querySelector('.status-strip .badge');
        if (stripBadge) {
          if (updated.data_status === 'VERIFIED') {
            stripBadge.className = 'badge badge-verified';
            stripBadge.textContent = 'Verified Hospital Layout';
          } else {
            stripBadge.className = 'badge badge-demo';
            stripBadge.textContent = 'Demonstration Layout Data — Not Verified Clinical Map';
          }
        }
        showAlert(`Hospital layout verification status updated to ${updated.data_status}.`);
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  if (healthBtn) {
    healthBtn.addEventListener('click', refreshHealthSummary);
  }

  const deptForm = document.getElementById('admin-dept-form');
  if (deptForm) {
    deptForm.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      try {
        const dept = await window.WaysaathiAPI.request('/api/v1/admin/departments/', {
          method: 'POST',
          body: {
            hospital: hospitalId,
            name: document.getElementById('dept-name').value.trim(),
            code: document.getElementById('dept-code').value.trim().toUpperCase(),
            category: document.getElementById('dept-category').value,
            opening_hours: document.getElementById('dept-hours').value.trim(),
            primary_location: document.getElementById('dept-location').value
              ? Number(document.getElementById('dept-location').value)
              : null,
            description: document.getElementById('dept-desc').value.trim(),
            is_emergency: document.getElementById('dept-is-emergency').checked,
          },
        });
        const tbody = document.getElementById('dept-table-body');
        if (tbody) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border-soft)';
          const td1 = document.createElement('td');
          td1.style.padding = '0.5rem';
          const strong = document.createElement('strong');
          strong.textContent = dept.name;
          td1.appendChild(strong);
          td1.appendChild(document.createTextNode(` (${dept.code})`));
          const td2 = document.createElement('td');
          td2.style.padding = '0.5rem';
          td2.textContent = dept.location_name || 'Unmapped';
          const td3 = document.createElement('td');
          td3.style.padding = '0.5rem';
          td3.textContent = dept.is_active ? 'Active' : 'Inactive';
          tr.appendChild(td1);
          tr.appendChild(td2);
          tr.appendChild(td3);
          tbody.appendChild(tr);
        }
        const countEl = document.getElementById('dept-count');
        if (countEl) countEl.textContent = String(Number(countEl.textContent || '0') + 1);
        deptForm.reset();
        refreshHealthSummary();
        showAlert(`Department "${dept.name}" created successfully.`);
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  const locForm = document.getElementById('admin-loc-form');
  if (locForm) {
    locForm.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      try {
        const loc = await window.WaysaathiAPI.request('/api/v1/admin/locations/', {
          method: 'POST',
          body: {
            hospital: hospitalId,
            floor: Number(locFloorSelect.value),
            node_type: document.getElementById('loc-type').value,
            code: document.getElementById('loc-code').value.trim().toUpperCase(),
            name: document.getElementById('loc-name').value.trim(),
            x: Number(locXInput.value),
            y: Number(locYInput.value),
            is_wheelchair_accessible: document.getElementById('loc-accessible').checked,
          },
        });
        appendLocationOption(
          document.getElementById('dept-location'),
          loc,
          `F${loc.floor_number} — ${loc.code} (${loc.name})`
        );
        appendLocationOption(
          document.getElementById('conn-source'),
          loc,
          `F${loc.floor_number} — ${loc.code}`
        );
        appendLocationOption(
          document.getElementById('conn-dest'),
          loc,
          `F${loc.floor_number} — ${loc.code}`
        );

        const qrTbody = document.getElementById('qr-table-body');
        if (qrTbody) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border-soft)';
          const td1 = document.createElement('td');
          td1.style.padding = '0.45rem';
          td1.textContent = `F${loc.floor_number}: ${loc.name}`;
          const td2 = document.createElement('td');
          td2.style.padding = '0.45rem';
          const codeEl = document.createElement('code');
          codeEl.textContent = loc.qr_token;
          td2.appendChild(codeEl);
          const td3 = document.createElement('td');
          td3.style.padding = '0.45rem';
          const a = document.createElement('a');
          a.href = `/navigate/?qr=${encodeURIComponent(loc.qr_token)}`;
          a.textContent = 'Open';
          td3.appendChild(a);
          tr.appendChild(td1);
          tr.appendChild(td2);
          tr.appendChild(td3);
          qrTbody.appendChild(tr);
        }
        const locCountEl = document.getElementById('loc-count');
        if (locCountEl) locCountEl.textContent = String(Number(locCountEl.textContent || '0') + 1);

        document.getElementById('loc-code').value = '';
        document.getElementById('loc-name').value = '';
        renderPickerFloor();
        refreshHealthSummary();
        showAlert(`Location "${loc.name}" created with QR token ${loc.qr_token}.`);
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  const floorForm = document.getElementById('admin-floor-form');
  if (floorForm) {
    floorForm.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      try {
        const floor = await window.WaysaathiAPI.request('/api/v1/admin/floors/', {
          method: 'POST',
          body: {
            hospital: hospitalId,
            floor_number: Number(document.getElementById('floor-num').value),
            name: document.getElementById('floor-name').value.trim(),
            svg_width: Number(document.getElementById('floor-width').value),
            svg_height: Number(document.getElementById('floor-height').value),
          },
        });
        if (locFloorSelect) {
          const opt = document.createElement('option');
          opt.value = String(floor.id);
          opt.textContent = `Floor ${floor.floor_number} — ${floor.name}`;
          locFloorSelect.appendChild(opt);
        }
        floorForm.reset();
        document.getElementById('floor-width').value = '1000';
        document.getElementById('floor-height').value = '650';
        showAlert(`Floor ${floor.floor_number} (${floor.name}) created successfully.`);
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  const connForm = document.getElementById('admin-conn-form');
  if (connForm) {
    connForm.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      try {
        const conn = await window.WaysaathiAPI.request('/api/v1/admin/connections/', {
          method: 'POST',
          body: {
            hospital: hospitalId,
            source: Number(document.getElementById('conn-source').value),
            destination: Number(document.getElementById('conn-dest').value),
            distance_meters: Number(document.getElementById('conn-dist').value),
            connection_type: document.getElementById('conn-type').value,
            is_wheelchair_accessible: document.getElementById('conn-accessible').checked,
            is_bidirectional: true,
          },
        });
        renderPickerFloor();
        refreshHealthSummary();
        showAlert(`Connection ${conn.source_code} ↔ ${conn.destination_code} added successfully.`);
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  document.querySelectorAll('.fb-status-select').forEach(function (sel) {
    sel.addEventListener('change', async function () {
      const fbId = sel.getAttribute('data-fb-id');
      try {
        await window.WaysaathiAPI.request(`/api/v1/admin/feedback/${fbId}/`, {
          method: 'PATCH',
          body: { status: sel.value },
        });
        showAlert('Feedback status updated.');
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  });
})();
