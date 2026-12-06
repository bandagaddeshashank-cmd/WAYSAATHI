(function () {
  const qrInput = document.getElementById('home-qr-input');
  const qrBtn = document.getElementById('home-qr-btn');
  const qrStatus = document.getElementById('home-qr-status');
  const startSelect = document.getElementById('home-start-select');
  const wheelchairCheck = document.getElementById('home-wheelchair-check');
  const emergencyBtn = document.getElementById('home-emergency-btn');
  const filterInput = document.getElementById('home-dept-filter');
  const deptGrid = document.getElementById('home-dept-grid');

  if (qrBtn && qrInput && startSelect) {
    qrBtn.addEventListener('click', async function () {
      const token = qrInput.value.trim();
      if (!token) {
        qrStatus.textContent = 'Enter a QR code token first (e.g. WS-DEMO-MAIN).';
        return;
      }
      qrStatus.textContent = 'Checking QR code...';
      try {
        const data = await window.WaysaathiAPI.request(
          `/api/v1/locations/qr/${encodeURIComponent(token)}/`
        );
        startSelect.value = String(data.location.id);
        qrStatus.textContent = `Current location set to ${data.location.name} (Floor ${data.location.floor_number}).`;
      } catch (err) {
        qrStatus.textContent = err.message;
      }
    });
  }

  if (emergencyBtn && startSelect) {
    emergencyBtn.addEventListener('click', function () {
      const params = new URLSearchParams();
      params.set('start', startSelect.value);
      params.set('emergency', '1');
      if (wheelchairCheck && wheelchairCheck.checked) {
        params.set('wheelchair', '1');
      }
      window.location.href = `/navigate/?${params.toString()}`;
    });
  }

  if (filterInput && deptGrid) {
    filterInput.addEventListener('input', function () {
      const q = filterInput.value.trim().toLowerCase();
      const cards = deptGrid.querySelectorAll('.dept-card');
      cards.forEach(function (card) {
        const text = card.getAttribute('data-dept-search') || '';
        card.hidden = q.length > 0 && !text.includes(q);
      });
    });

    deptGrid.querySelectorAll('.home-dept-go').forEach(function (link) {
      link.addEventListener('click', function (ev) {
        ev.preventDefault();
        const deptId = link.getAttribute('data-dept-id');
        const params = new URLSearchParams();
        if (startSelect && startSelect.value) {
          params.set('start', startSelect.value);
        }
        if (deptId) {
          params.set('dest_dept', deptId);
        }
        if (wheelchairCheck && wheelchairCheck.checked) {
          params.set('wheelchair', '1');
        }
        window.location.href = `/navigate/?${params.toString()}`;
      });
    });
  }
})();
