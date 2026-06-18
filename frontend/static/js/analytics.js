// EdgeGen Predict — Analytics JS

let healthData = {};
let failureData = {};

async function loadAllCharts() {
  const days = document.getElementById('days-range').value;

  try {
    // Load KPIs
    const overview = await apiFetch('/api/analytics/overview');
    document.getElementById('kpi-avg-health').textContent = overview.avg_health_score + '%';
    document.getElementById('kpi-alerts').textContent = overview.unacknowledged_alerts;
    document.getElementById('kpi-risk').textContent = overview.highest_risk_probability + '%';
    document.getElementById('kpi-machines').textContent = overview.total_machines;

    // Load trend data
    healthData = await apiFetch(`/api/analytics/health-trends?days=${days}`);
    failureData = await apiFetch(`/api/analytics/failure-trends?days=${days}`);
    const alertTrends = await apiFetch(`/api/analytics/alert-trends?days=${days}`);
    const statusDist = await apiFetch('/api/analytics/machine-status-distribution');

    // Populate machine selectors
    const machineIds = Object.keys(healthData);
    populateSelector('health-machine-select', machineIds);
    populateSelector('failure-machine-select', machineIds);
    populateSelector('sensor-machine-select', machineIds);

    // Render charts
    renderHealthTrend();
    renderFailureTrend();
    renderSensorDive();
    renderAlertTrend(alertTrends);
    renderStatusDist(statusDist);

  } catch (err) {
    console.error('Analytics error:', err);
  }
}

function populateSelector(id, machineIds) {
  const sel = document.getElementById(id);
  if (!sel) return;
  const current = sel.value;
  sel.innerHTML = machineIds.map(mid => {
    const name = healthData[mid]?.name || mid;
    return `<option value="${mid}" ${mid === current ? 'selected' : ''}>${name}</option>`;
  }).join('');
}

function renderHealthTrend() {
  const sel = document.getElementById('health-machine-select');
  const mid = sel?.value;
  if (!mid || !healthData[mid]) return;

  const d = healthData[mid];
  if (d.timestamps.length === 0) {
    clearChart('healthTrendChart');
    return;
  }

  const labels = d.timestamps.map(formatTs);
  const ctx = document.getElementById('healthTrendChart')?.getContext('2d');
  if (!ctx) return;

  makeLineChart('healthTrendChart', labels, [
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
      label: 'Vibration (mm/s)',
      data: d.vibration,
      borderColor: '#e74c3c',
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 1.5,
      fill: false
    }
  ]);
}

function renderFailureTrend() {
  const sel = document.getElementById('failure-machine-select');
  const mid = sel?.value;
  if (!mid || !failureData[mid]) return;

  const d = failureData[mid];
  if (d.timestamps.length === 0) {
    clearChart('failureTrendChart');
    return;
  }

  const labels = d.timestamps.map(formatTs);
  const ctx = document.getElementById('failureTrendChart')?.getContext('2d');
  if (!ctx) return;

  makeLineChart('failureTrendChart', labels, [
    {
      label: 'Failure Probability %',
      data: d.failure_probability,
      borderColor: '#e74c3c',
      backgroundColor: GRADIENT_RED(ctx),
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 2,
      fill: true
    }
  ], { yAxis: { min: 0, max: 100 } });
}

function renderSensorDive() {
  const machSel = document.getElementById('sensor-machine-select');
  const typeSel = document.getElementById('sensor-type-select');
  const mid = machSel?.value;
  const sensorType = typeSel?.value || 'temperature';

  if (!mid || !healthData[mid]) return;

  const d = healthData[mid];
  const values = d[sensorType] || [];
  const labels = d.timestamps.map(formatTs);

  if (labels.length === 0) { clearChart('sensorDiveChart'); return; }

  const colorMap = { temperature: '#ffc107', pressure: '#0d6efd', vibration: '#e74c3c' };
  const color = colorMap[sensorType] || '#0d6efd';
  const ctx = document.getElementById('sensorDiveChart')?.getContext('2d');
  if (!ctx) return;

  const gradient = ctx.createLinearGradient(0, 0, 0, 200);
  gradient.addColorStop(0, color + '44');
  gradient.addColorStop(1, color + '00');

  makeLineChart('sensorDiveChart', labels, [
    {
      label: sensorType.charAt(0).toUpperCase() + sensorType.slice(1),
      data: values,
      borderColor: color,
      backgroundColor: gradient,
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 2,
      fill: true
    }
  ]);
}

function renderAlertTrend(data) {
  if (!data.dates || data.dates.length === 0) {
    clearChart('alertTrendChart');
    return;
  }

  const el = document.getElementById('alertTrendChart');
  if (!el) return;
  if (el._chart) el._chart.destroy();

  el._chart = new Chart(el, {
    type: 'bar',
    data: {
      labels: data.dates,
      datasets: [
        {
          label: 'Warning',
          data: data.warning,
          backgroundColor: 'rgba(255,193,7,0.6)',
          borderColor: '#ffc107',
          borderWidth: 1,
          borderRadius: 4
        },
        {
          label: 'Critical',
          data: data.critical,
          backgroundColor: 'rgba(220,53,69,0.6)',
          borderColor: '#dc3545',
          borderWidth: 1,
          borderRadius: 4
        }
      ]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: true, labels: { boxWidth: 10 } } },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, stacked: true },
        y: { grid: { color: 'rgba(255,255,255,0.04)' }, stacked: true, beginAtZero: true }
      }
    }
  });
}

function renderStatusDist(data) {
  const labels = Object.keys(data);
  const values = Object.values(data);
  const colorMap = { healthy: '#2ecc71', warning: '#f39c12', critical: '#e74c3c', offline: '#6c757d' };
  const colors = labels.map(l => colorMap[l] || '#adb5bd');
  makeDoughnutChart('statusDistChart', labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)), values, colors);
}

function clearChart(id) {
  const el = document.getElementById(id);
  if (el && el._chart) { el._chart.destroy(); el._chart = null; }
}

// Init
loadAllCharts();
setInterval(loadAllCharts, 30000);
