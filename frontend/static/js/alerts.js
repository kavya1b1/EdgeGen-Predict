// EdgeGen Predict — Alerts JS

let currentAlertFilter = 'all';

async function loadAlertSummary() {
  try {
    const data = await apiFetch('/api/alerts/summary');
    document.getElementById('count-critical').textContent = data.critical_unacked;
    document.getElementById('count-warning').textContent = data.warning_unacked;
    document.getElementById('count-total').textContent = data.total;
  } catch (err) { console.error(err); }
}

async function loadAlerts(filter, btn) {
  currentAlertFilter = filter;
  if (btn) {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }

  const container = document.getElementById('alerts-container');
  container.innerHTML = '<div class="text-center py-4 text-muted"><div class="spinner-border spinner-border-sm me-2"></div>Loading...</div>';

  try {
    let url = '/api/alerts/?limit=50';
    if (filter === 'critical') url += '&severity=critical';
    if (filter === 'warning') url += '&severity=warning';
    if (filter === 'unacked') url += '&acknowledged=false';

    const alerts = await apiFetch(url);

    if (!alerts || alerts.length === 0) {
      container.innerHTML = `
        <div class="text-center py-5 text-muted">
          <i class="bi bi-bell-slash" style="font-size:2rem;opacity:0.3"></i>
          <div class="mt-2">No alerts found</div>
        </div>`;
      return;
    }

    container.innerHTML = alerts.map(a => `
      <div class="alert-item" id="alert-${a.id}" style="${a.is_acknowledged ? 'opacity:0.5' : ''}">
        <div class="alert-dot ${a.severity}" style="margin-top:6px"></div>
        <div class="flex-grow-1">
          <div class="d-flex justify-content-between align-items-start">
            <div>
              <div class="alert-message">
                <span class="fw-semibold" style="color:#7cb9ff">${a.machine_name}</span>
                <span class="text-muted mx-1">·</span>
                ${a.message}
              </div>
              <div class="alert-meta mt-1">
                <span class="badge bg-secondary me-1">${a.alert_type}</span>
                <span class="badge ${a.severity === 'critical' ? 'bg-danger' : 'bg-warning text-dark'} me-2">${a.severity.toUpperCase()}</span>
                ${timeAgo(a.created_at)}
                ${a.is_acknowledged ? ' · <span class="text-success">✓ Acknowledged</span>' : ''}
              </div>
              <div class="alert-meta" style="margin-top:2px">
                Value: <strong>${a.value?.toFixed(2)}</strong>
                &nbsp;|&nbsp; Threshold: <strong>${a.threshold?.toFixed(2)}</strong>
              </div>
            </div>
            ${!a.is_acknowledged ? `
              <button class="btn btn-sm btn-outline-success py-0 px-2 ms-2" onclick="acknowledgeAlert(${a.id})">
                <i class="bi bi-check"></i> Ack
              </button>` : ''}
          </div>
        </div>
      </div>
    `).join('');

  } catch (err) {
    container.innerHTML = `<div class="text-center py-4 text-danger">Error: ${err.message}</div>`;
  }
}

async function acknowledgeAlert(alertId) {
  try {
    await apiFetch(`/api/alerts/${alertId}/acknowledge`, { method: 'PUT' });
    const el = document.getElementById(`alert-${alertId}`);
    if (el) {
      el.style.opacity = '0.5';
      const btn = el.querySelector('button');
      if (btn) btn.remove();
      const meta = el.querySelector('.alert-meta');
      if (meta) meta.innerHTML += ' · <span class="text-success">✓ Acknowledged</span>';
    }
    await loadAlertSummary();
  } catch (err) {
    alert('Failed to acknowledge: ' + err.message);
  }
}

async function acknowledgeAll() {
  const alerts = await apiFetch('/api/alerts/?acknowledged=false&limit=100');
  if (!alerts || alerts.length === 0) { alert('No unacknowledged alerts.'); return; }

  for (const a of alerts) {
    try { await apiFetch(`/api/alerts/${a.id}/acknowledge`, { method: 'PUT' }); }
    catch (_) {}
  }

  await loadAlertSummary();
  await loadAlerts(currentAlertFilter);
}

// Init
loadAlertSummary();
loadAlerts('all');
setInterval(() => { loadAlertSummary(); loadAlerts(currentAlertFilter); }, 15000);
