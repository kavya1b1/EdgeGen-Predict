// EdgeGen Predict — Machines JS

let allMachines = [];
let currentFilter = 'all';
let selectedMachineId = null;
let modalSensorChart = null;
let modalPredChart = null;
let modalGaugeChart = null;

async function loadMachines() {
  try {
    const machines = await apiFetch('/api/machines/');
    allMachines = machines;
    renderTable(machines);
  } catch (err) {
    document.getElementById('machines-tbody').innerHTML =
      `<tr><td colspan="10" class="text-center py-4 text-danger">Failed to load: ${err.message}</td></tr>`;
  }
}

function renderTable(machines) {
  const filtered = currentFilter === 'all' ? machines : machines.filter(m => m.status === currentFilter);
  const tbody = document.getElementById('machines-tbody');

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="10" class="text-center py-4 text-muted">No machines found for this filter.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(m => {
    const s = m.latest_sensor;
    const hc = healthColor(m.health_score);
    return `
    <tr class="machine-row" data-id="${m.machine_id}" onclick="openMachineModal('${m.machine_id}')" style="cursor:pointer">
      <td>
        <div class="fw-semibold">${m.name}</div>
        <div class="text-muted" style="font-size:0.72rem">${m.machine_id}</div>
      </td>
      <td><span class="badge bg-secondary">${m.type}</span></td>
      <td class="text-muted" style="font-size:0.8rem">${m.location || '—'}</td>
      <td class="${s && s.temperature > 85 ? 'text-danger fw-bold' : ''}">${s ? s.temperature.toFixed(1) : '—'}</td>
      <td class="${s && s.pressure > 130 ? 'text-warning fw-bold' : ''}">${s ? s.pressure.toFixed(1) : '—'}</td>
      <td>${s ? Math.round(s.rpm) : '—'}</td>
      <td class="${s && s.vibration > 4.5 ? 'text-danger fw-bold' : ''}">${s ? s.vibration.toFixed(2) : '—'}</td>
      <td>
        <div style="display:flex;align-items:center;gap:8px">
          <div class="health-bar" style="width:60px;height:5px;background:rgba(255,255,255,0.08);border-radius:3px;overflow:hidden">
            <div style="width:${m.health_score}%;height:100%;background:${hc};border-radius:3px"></div>
          </div>
          <span style="font-size:0.8rem;color:${hc};font-weight:600">${m.health_score.toFixed(0)}%</span>
        </div>
      </td>
      <td>${statusBadge(m.status)}</td>
      <td onclick="event.stopPropagation()">
        <div class="d-flex gap-1">
          <button class="btn btn-sm btn-outline-primary py-0 px-2" onclick="openMachineModal('${m.machine_id}')">
            <i class="bi bi-eye"></i>
          </button>
          <button class="btn btn-sm btn-outline-warning py-0 px-2" onclick="markMachineMaintenanceDirect('${m.machine_id}')">
            <i class="bi bi-wrench"></i>
          </button>
        </div>
      </td>
    </tr>`;
  }).join('');
}

function filterMachines(filter, btn) {
  currentFilter = filter;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderTable(allMachines);
}

async function openMachineModal(machineId) {
  selectedMachineId = machineId;

  // Update report link
  document.getElementById('md-report-link').href = 'reports.html#' + machineId;

  const modal = new bootstrap.Modal(document.getElementById('machineModal'));
  modal.show();

  try {
    const data = await apiFetch(`/api/machines/${machineId}`);
    const m = data.machine;
    const history = data.sensor_history;

    document.getElementById('modal-machine-name').textContent = `${m.name} (${m.machine_id})`;

    const latest = history.length > 0 ? history[history.length - 1] : null;
    if (latest) {
      document.getElementById('md-temp').textContent = latest.temperature.toFixed(1) + ' °C';
      document.getElementById('md-pressure').textContent = latest.pressure.toFixed(1) + ' PSI';
      document.getElementById('md-rpm').textContent = Math.round(latest.rpm);
      document.getElementById('md-vibration').textContent = latest.vibration.toFixed(2) + ' mm/s';
    }

    // Health gauge (simple doughnut)
    const hc = healthColor(m.health_score);
    document.getElementById('md-health').textContent = m.health_score.toFixed(1) + '%';
    document.getElementById('md-health').style.color = hc;
    document.getElementById('md-status-badge').innerHTML = statusBadge(m.status);

    // Prediction
    const pred = await apiFetch(`/api/predictions/${machineId}`);
    if (pred && pred.length > 0) {
      const p = pred[0];
      document.getElementById('md-failure-prob').textContent =
        `Failure prob: ${(p.failure_probability * 100).toFixed(1)}%`;
      document.getElementById('md-failure-window').textContent =
        `Est. failure in: ${p.estimated_failure_hours}h`;
    }

    // Gauge chart
    const gaugeCtx = document.getElementById('modalGaugeChart');
    if (gaugeCtx._chart) gaugeCtx._chart.destroy();
    gaugeCtx._chart = new Chart(gaugeCtx, {
      type: 'doughnut',
      data: {
        datasets: [{
          data: [m.health_score, 100 - m.health_score],
          backgroundColor: [hc, 'rgba(255,255,255,0.06)'],
          borderWidth: 0
        }]
      },
      options: {
        cutout: '75%',
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        animation: { duration: 600 }
      }
    });

    // Anomaly detection
    await loadAnomalies(machineId, latest);

    // Sensor history chart
    if (history.length > 0) {
      const labels = history.map(r => formatTs(r.recorded_at));
      const ctx = document.getElementById('modalSensorChart').getContext('2d');
      const sensorCtx = document.getElementById('modalSensorChart');
      if (sensorCtx._chart) sensorCtx._chart.destroy();
      sensorCtx._chart = new Chart(sensorCtx, {
        type: 'line',
        data: {
          labels,
          datasets: [
            {
              label: 'Temperature',
              data: history.map(r => r.temperature),
              borderColor: '#ffc107',
              tension: 0.4,
              pointRadius: 0,
              borderWidth: 2
            },
            {
              label: 'Pressure',
              data: history.map(r => r.pressure),
              borderColor: '#0d6efd',
              tension: 0.4,
              pointRadius: 0,
              borderWidth: 2
            }
          ]
        },
        options: {
          responsive: true,
          plugins: { legend: { display: true, labels: { boxWidth: 8 } } },
          scales: {
            x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { maxTicksLimit: 6 } },
            y: { grid: { color: 'rgba(255,255,255,0.04)' } }
          }
        }
      });

      // Failure probability trend
      if (pred && pred.length > 0) {
        const predLabels = pred.map(p => formatTs(p.predicted_at)).reverse();
        const predData = pred.map(p => (p.failure_probability * 100).toFixed(1)).reverse();
        const predCtx = document.getElementById('modalPredChart');
        if (predCtx._chart) predCtx._chart.destroy();
        predCtx._chart = new Chart(predCtx, {
          type: 'line',
          data: {
            labels: predLabels,
            datasets: [{
              label: 'Failure Prob %',
              data: predData,
              borderColor: '#e74c3c',
              backgroundColor: 'rgba(231,76,60,0.1)',
              tension: 0.4,
              pointRadius: 0,
              borderWidth: 2,
              fill: true
            }]
          },
          options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
              x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { maxTicksLimit: 6 } },
              y: { grid: { color: 'rgba(255,255,255,0.04)' }, min: 0, max: 100 }
            }
          }
        });
      }
    }

  } catch (err) {
    console.error('Modal error:', err);
  }
}

async function loadAnomalies(machineId, latestSensor) {
  const container = document.getElementById('md-anomalies');
  if (!latestSensor) {
    container.innerHTML = '<div class="text-muted small">No sensor data available.</div>';
    return;
  }

  // Fetch latest alerts for this machine
  try {
    const alerts = await apiFetch(`/api/alerts/?limit=10`);
    const machineAlerts = alerts.filter(a => a.machine_id === machineId && !a.is_acknowledged).slice(0, 5);

    if (machineAlerts.length === 0) {
      container.innerHTML = '<div class="text-success small"><i class="bi bi-check-circle me-1"></i>No active anomalies detected.</div>';
      return;
    }

    container.innerHTML = machineAlerts.map(a => `
      <div class="alert-item">
        <div class="alert-dot ${a.severity}"></div>
        <div>
          <div class="alert-message" style="font-size:0.8rem">${a.message}</div>
          <div class="alert-meta">${a.severity.toUpperCase()} · ${timeAgo(a.created_at)}
            <button class="btn btn-link btn-sm p-0 ms-2" style="font-size:0.7rem;color:#0d6efd" onclick="acknowledgeAlertInline(${a.id}, this)">Acknowledge</button>
          </div>
        </div>
      </div>
    `).join('');
  } catch (err) {
    container.innerHTML = '<div class="text-muted small">Could not load anomalies.</div>';
  }
}

async function acknowledgeAlertInline(alertId, btn) {
  try {
    await apiFetch(`/api/alerts/${alertId}/acknowledge`, { method: 'PUT' });
    btn.closest('.alert-item').style.opacity = '0.4';
    btn.textContent = 'Acknowledged';
    btn.disabled = true;
  } catch (err) {
    alert('Failed to acknowledge alert.');
  }
}

async function markMaintenance() {
  if (!selectedMachineId) return;
  await markMachineMaintenanceDirect(selectedMachineId);
}

async function markMachineMaintenanceDirect(machineId) {
  try {
    await apiFetch(`/api/machines/${machineId}/maintenance`, { method: 'PUT' });
    await loadMachines();
    bootstrap.Modal.getInstance(document.getElementById('machineModal'))?.hide();
    showToast('Maintenance recorded successfully.', 'success');
  } catch (err) {
    alert('Failed to mark maintenance: ' + err.message);
  }
}

async function addMachine() {
  const machine_id = document.getElementById('new-machine-id').value.trim();
  const name = document.getElementById('new-machine-name').value.trim();
  const type = document.getElementById('new-machine-type').value;
  const location = document.getElementById('new-machine-location').value.trim();

  if (!machine_id || !name) { alert('Machine ID and Name are required.'); return; }

  try {
    await apiFetch('/api/machines/', {
      method: 'POST',
      body: JSON.stringify({ machine_id, name, type, location })
    });
    bootstrap.Modal.getInstance(document.getElementById('addMachineModal')).hide();
    await loadMachines();
    showToast('Machine added successfully.', 'success');
  } catch (err) {
    alert('Error: ' + err.message);
  }
}

function showToast(msg, type = 'primary') {
  const toast = document.createElement('div');
  toast.className = `toast-msg alert alert-${type}`;
  toast.style.cssText = 'position:fixed;bottom:1.5rem;right:1.5rem;z-index:9999;padding:0.75rem 1.25rem;border-radius:10px;box-shadow:0 4px 20px rgba(0,0,0,0.4)';
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// Init
loadMachines();
setInterval(loadMachines, 20000);
