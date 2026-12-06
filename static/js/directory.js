(function () {
  const grid = document.getElementById('dir-grid');
  if (!grid) return;

  const hospitalId = grid.getAttribute('data-hospital-id');
  const searchInput = document.getElementById('dir-search');
  const categorySelect = document.getElementById('dir-category');
  const floorSelect = document.getElementById('dir-floor');
  const statusEl = document.getElementById('dir-status');

  let debounceTimer = null;

  function makeBadge(text, extraClass) {
    const span = document.createElement('span');
    span.className = extraClass ? `badge ${extraClass}` : 'badge';
    span.textContent = text;
    return span;
  }

  function renderDepartments(departments) {
    grid.innerHTML = '';
    statusEl.textContent = `Showing ${departments.length} department(s)`;

    if (!departments.length) {
      const empty = document.createElement('div');
      empty.className = 'card';
      empty.textContent = 'No departments match your search filters.';
      grid.appendChild(empty);
      return;
    }

    departments.forEach(function (dept) {
      const card = document.createElement('article');
      card.className = 'card dept-card';

      const top = document.createElement('div');
      const meta = document.createElement('div');
      meta.className = 'dept-meta';
      meta.appendChild(makeBadge(dept.category_display, ''));
      if (dept.is_emergency) {
        meta.appendChild(makeBadge('Emergency', 'badge-emergency'));
      }
      if (dept.location && dept.location.is_wheelchair_accessible) {
        meta.appendChild(makeBadge('Wheelchair Accessible', 'badge-accessible'));
      }
      top.appendChild(meta);

      const h2 = document.createElement('h2');
      h2.style.fontSize = '1.25rem';
      h2.style.marginTop = '0.6rem';
      h2.style.marginBottom = '0.25rem';
      h2.textContent = dept.name;
      top.appendChild(h2);

      const desc = document.createElement('p');
      desc.style.margin = '0 0 0.5rem';
      desc.style.fontSize = '0.95rem';
      desc.style.color = 'var(--text-navy-muted)';
      desc.textContent = dept.description || '';
      top.appendChild(desc);

      const details = document.createElement('p');
      details.style.margin = '0';
      details.style.fontSize = '0.9rem';
      const locText = dept.location
        ? `Floor ${dept.location.floor_number} (${dept.location.floor_name}) — ${dept.location.code}`
        : 'Not yet mapped';
      details.innerHTML = '';
      const hoursStrong = document.createElement('strong');
      hoursStrong.textContent = 'Hours: ';
      details.appendChild(hoursStrong);
      details.appendChild(document.createTextNode(dept.opening_hours || 'N/A'));
      details.appendChild(document.createElement('br'));
      const locStrong = document.createElement('strong');
      locStrong.textContent = 'Location: ';
      details.appendChild(locStrong);
      details.appendChild(document.createTextNode(locText));
      top.appendChild(details);

      card.appendChild(top);

      if (dept.location) {
        const go = document.createElement('a');
        go.className = dept.is_emergency ? 'btn btn-emergency' : 'btn btn-primary';
        go.href = `/navigate/?dest_dept=${encodeURIComponent(dept.id)}`;
        go.textContent = 'Navigate Here';
        card.appendChild(go);
      }

      grid.appendChild(card);
    });
  }

  async function refreshDirectory() {
    const params = new URLSearchParams();
    if (searchInput.value.trim()) params.set('q', searchInput.value.trim());
    if (categorySelect.value) params.set('category', categorySelect.value);
    if (floorSelect.value) params.set('floor_id', floorSelect.value);

    try {
      const data = await window.WaysaathiAPI.request(
        `/api/v1/hospitals/${hospitalId}/departments/?${params.toString()}`
      );
      renderDepartments(data);
    } catch (err) {
      statusEl.textContent = err.message;
    }
  }

  function scheduleRefresh() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(refreshDirectory, 180);
  }

  searchInput.addEventListener('input', scheduleRefresh);
  categorySelect.addEventListener('change', refreshDirectory);
  floorSelect.addEventListener('change', refreshDirectory);
})();
