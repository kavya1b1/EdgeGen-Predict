// EdgeGen Predict — Dashboard JS

let allMachines = [];
let healthChartData = {};
let healthChart = null;

async function loadDashboard() {
  try {
    // Load overview stats
    const overview = await apiFetch('/api/analytics/overview');
    document.getElementById('stat-total').textContent   = overview.total_machines;
    document.getElementById('stat-healthy').textContent = overview.healthy;
    document.getElementById('stat-warning').textContent = overview.warning;
    document.getElementById('stat-critical').textContent = overview.critical;

    // Update timestamp
    document.getElementById('last-updated').textContent = 'Updated ' + new Date().toLocaleTimeString();

    // Load machines
    await loadMachineCards();

    // Load charts
    await loadStatusChart(overview);
    await loadHealthChart();
    await loadRecentAlerts();
    await loadRiskRanking();

  } catch (err) {
    console.error('Dashboard load error:', err);
  }
}

async function loadMachineCards() {
  const machines = await apiFetch('/api/machines/');
  allMachines = machines;

  const container = document.getElementById('machine-cards');
  if (!machines || machines.length === 0) {
    container.innerHTML = '<div class="col-12 text-center py-4 text-muted">No machines found. Add machines or run the edge simulator.</div>';
    return;
  }

  container.innerHTML = machines.map(m => {
    const s = m.latest_sensor;
    const hc = healthColor(m.health_score);
    return `
    <div class="col-sm-6 col-lg-4">
      <div class="machine-card status-${m.status}" onclick="window.location.href='machines.html'">
        <div class="d-flex justify-content-between align-items-start mb-1">
          <div>
            <div class="machine-card-title">${m.name}</div>
            <div class="machine-card-sub">${m.type} · ${m.location || 'Unknown'}</div>
          </div>
          ${statusBadge(m.status)}
        </div>
        <div class="sensor-grid">
          <div class="sensor-item">
            <div class="sensor-label">Temperature</div>
            <div class="sensor-value">${s ? s.temperature.toFixed(1) + '°C' : '—'}</div>
          </div>
          <div class="sensor-item">
            <div class="sensor-label">Pressure</div>
            <div class="sensor-value">${s ? s.pressure.toFixed(1) + ' PSI' : '—'}</div>
          </div>
          <div class="sensor-item">
            <div class="sensor-label">RPM</div>
            <div class="sensor-value">${s ? Math.round(s.rpm) : '—'}</div>
          </div>
          <div class="sensor-item">
            <div class="sensor-label">Vibration</div>
            <div class="sensor-value">${s ? s.vibration.toFixed(2) + ' mm/s' : '—'}</div>
          </div>
        </div>
        <div class="health-bar-wrap">
          <div class="health-bar-label">
            <span>Health Score</span>
            <span style="color:${hc}">${m.health_score.toFixed(1)}%</span>
          </div>
          <div class="health-bar">
            <div class="health-bar-fill" style="width:${m.health_score}%;background:${hc}"></div>
          </div>
        </div>
      </div>
    </div>`;
  }).join('');
}

async function loadStatusChart(overview) {
  const labels = [], data = [], colors = [];
  if (overview.healthy > 0)  { labels.push('Healthy');  data.push(overview.healthy);  colors.push('#2ecc71'); }
  if (overview.warning > 0)  { labels.push('Warning');  data.push(overview.warning);  colors.push('#f39c12'); }
  if (overview.critical > 0) { labels.push('Critical'); data.push(overview.critical); colors.push('#e74c3c'); }
  if (labels.length === 0)   { labels.push('No Data'); data.push(1); colors.push('#6c757d'); }

  makeDoughnutChart('statusChart', labels, data, colors);
}

async function loadHealthChart() {
  try {
    const trends = await apiFetch('/api/analytics/health-trends?days=1');
    healthChartData = trends;

    // Populate selector
    const sel = document.getElementById('health-chart-machine');
    sel.innerHTML = Object.entries(trends).map(([id, d]) =>
      `<option value="${id}">${d.name}</option>`
    ).join('');

    updateHealthChart();
  } catch (err) {
    console.error('Health chart error:', err);
  }
}

function updateHealthChart() {
  const sel = document.getElementById('health-chart-machine');
  const machineId = sel.value;
  const d = healthChartData[machineId];
  if (!d || d.timestamps.length === 0) {
    const ctx = document.getElementById('healthChart');
    if (ctx && ctx._chart) ctx._chart.destroy();
    return;
  }

  const labels = d.timestamps.map(formatTs);
  const ctx = document.getElementById('healthChart').getContext('2d');

  makeLineChart('healthChart', labels, [
    {
      label: 'Temperature (°C)',
      data: d.temperature,
      borderColor: '#ffc107',
      backgroundColor: GRADIENT_RED(ctx),
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 2,
      fill: true
    },
    {
      label: 'Vibration',
      data: d.vibration,
      borderColor: '#e74c3c',
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 2,
      fill: false
    }
  ]);
}

async function loadRecentAlerts() {
  try {
    const alerts = await apiFetch('/api/alerts/?limit=6');
    const container = document.getElementById('recent-alerts');

    if (!alerts || alerts.length === 0) {
      container.innerHTML = '<div class="text-center py-3 text-muted small">No alerts</div>';
      return;
    }

    container.innerHTML = alerts.map(a => `
      <div class="alert-item">
        <div class="alert-dot ${a.severity}"></div>
        <div>
          <div class="alert-message">${a.machine_name} — ${a.message}</div>
          <div class="alert-meta">${a.severity.toUpperCase()} · ${timeAgo(a.created_at)} ${a.is_acknowledged ? '· <span class="text-success">Acknowledged</span>' : ''}</div>
        </div>
      </div>
    `).join('');
  } catch (err) {
    console.error(err);
  }
}

async function loadRiskRanking() {
  try {
    const preds = await apiFetch('/api/predictions/');
    const container = document.getElementById('risk-ranking');

    if (!preds || preds.length === 0) {
      container.innerHTML = '<div class="text-center py-3 text-muted small">No predictions yet</div>';
      return;
    }

    const sorted = preds
      .filter(p => p.prediction)
      .sort((a, b) => b.prediction.failure_probability - a.prediction.failure_probability)
      .slice(0, 6);

    container.innerHTML = sorted.map(p => {
      const prob = p.prediction.failure_probability * 100;
      const color = prob >= 70 ? '#e74c3c' : prob >= 30 ? '#f39c12' : '#2ecc71';
      return `
        <div class="risk-row">
          <div class="risk-machine">${p.machine_name}</div>
          <div class="risk-bar-wrap">
            <div class="risk-bar-fill" style="width:${prob.toFixed(1)}%;background:${color}"></div>
          </div>
          <div class="risk-value" style="color:${color}">${prob.toFixed(1)}%</div>
        </div>
      `;
    }).join('');
  } catch (err) {
    console.error(err);
  }
}

// Load dashboard and auto-refresh every 15 seconds
loadDashboard();
setInterval(loadDashboard, 15000);
