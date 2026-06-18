// EdgeGen Predict — Reports JS

let machines = [];
let currentReportId = null;
let currentMachineId = null;

async function loadMachines() {
  try {
    machines = await apiFetch('/api/machines/');
    populateMachineSelectors();
  } catch (err) {
    console.error('Failed to load machines:', err);
  }
}

function populateMachineSelectors() {
  const opts = machines.map(m =>
    `<option value="${m.machine_id}">${m.name} (${m.machine_id}) — ${m.status.toUpperCase()}</option>`
  ).join('');

  document.getElementById('report-machine-select').innerHTML = opts;
  document.getElementById('history-machine-select').innerHTML =
    '<option value="">Select machine</option>' + opts;

  const hash = window.location.hash.replace('#', '');
  if (hash) {
    document.getElementById('report-machine-select').value = hash;
    document.getElementById('history-machine-select').value = hash;
  }
}

async function generateReport() {
  const machineId = document.getElementById('report-machine-select').value;

  if (!machineId) {
    alert('Select a machine.');
    return;
  }

  const btn = document.getElementById('gen-btn');
  const originalText = btn.innerHTML;

  btn.innerHTML =
    '<span class="spinner-border spinner-border-sm me-2"></span>Analyzing with Groq AI...';
  btn.disabled = true;

  document.getElementById('report-display').classList.add('d-none');

  try {
    const report = await apiFetch(
      `/api/reports/${machineId}/generate`,
      {
        method: 'POST'
      }
    );

    currentReportId = report.report_id;
    currentMachineId = machineId;

    renderReport(report);
  } catch (err) {
    console.error(err);
    alert('Failed to generate report: ' + err.message);
  } finally {
    btn.innerHTML = originalText;
    btn.disabled = false;
  }
}

async function downloadPdf(machineId, reportId) {
  try {
    const token =
      localStorage.getItem('edgegen_token') ||
      localStorage.getItem('token') ||
      localStorage.getItem('access_token');

    if (!token) {
      alert('Authentication token missing. Please login again.');
      return;
    }

    const response = await fetch(
      `/api/reports/${machineId}/pdf/${reportId}`,
      {
        method: 'GET',
        headers: {
          Authorization: `Bearer ${token}`
        }
      }
    );

    if (!response.ok) {
      const text = await response.text();
      throw new Error(`HTTP ${response.status}: ${text}`);
    }

    const blob = await response.blob();

    const url = window.URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = `report_${machineId}_${reportId}.pdf`;

    document.body.appendChild(a);
    a.click();
    a.remove();

    window.URL.revokeObjectURL(url);

  } catch (err) {
    console.error('PDF download failed:', err);
    alert('PDF download failed: ' + err.message);
  }
}

function renderReport(r) {
  const display = document.getElementById('report-display');

  display.classList.remove('d-none');

  document.getElementById('rpt-machine-name').textContent =
    r.machine_name;

  document.getElementById('rpt-priority-badge').innerHTML =
    priorityBadge(r.priority);

  document.getElementById('rpt-downtime').textContent =
    r.estimated_downtime
      ? r.estimated_downtime + ' hours'
      : '—';

  const prob = r.prediction?.failure_probability;

  document.getElementById('rpt-failure-prob').textContent =
    prob !== undefined
      ? (prob * 100).toFixed(1) + '%'
      : '—';

  document.getElementById('rpt-failure-window').textContent =
    r.prediction?.estimated_failure_hours
      ? r.prediction.estimated_failure_hours + ' hours'
      : '—';

  document.getElementById('rpt-risk-summary').textContent =
    r.risk_summary || '—';

  document.getElementById('rpt-root-cause').textContent =
    r.root_cause || '—';

  document.getElementById('rpt-recommendations').textContent =
    r.recommendations || '—';

  const anomContainer =
    document.getElementById('rpt-anomalies');

  if (!r.anomalies || r.anomalies.length === 0) {
    anomContainer.innerHTML = `
      <span class="text-success small">
        <i class="bi bi-check-circle me-1"></i>
        No anomalies detected
      </span>
    `;
  } else {
    anomContainer.innerHTML = r.anomalies.map(a => `
      <div class="d-inline-block me-2 mb-2">
        <span class="badge ${
          a.severity === 'critical'
            ? 'bg-danger'
            : 'bg-warning text-dark'
        } px-2 py-1">
          ${a.label}: ${a.value?.toFixed(1)} (${a.severity})
        </span>
      </div>
    `).join('');
  }

  const pdfBtn =
    document.getElementById('rpt-pdf-btn');

  pdfBtn.onclick = () =>
    downloadPdf(r.machine_id, r.report_id);

  display.scrollIntoView({
    behavior: 'smooth',
    block: 'start'
  });

  document.getElementById('history-machine-select').value =
    r.machine_id;

  loadReportHistory();
}

async function loadReportHistory() {
  const machineId =
    document.getElementById('history-machine-select').value;

  const container =
    document.getElementById('report-history');

  if (!machineId) {
    container.innerHTML =
      '<div class="text-center py-3 text-muted small">Select a machine to view history</div>';
    return;
  }

  try {
    const reports =
      await apiFetch(`/api/reports/${machineId}`);

    if (!reports || reports.length === 0) {
      container.innerHTML =
        '<div class="text-center py-3 text-muted small">No reports for this machine yet.</div>';
      return;
    }

    container.innerHTML = reports.map(r => `
      <div class="alert-item">
        <div class="alert-dot warning"></div>

        <div class="flex-grow-1">
          <div class="d-flex justify-content-between align-items-start">

            <div>
              <div class="alert-message" style="font-size:0.82rem">
                ${r.risk_summary || 'Report #' + r.id}
              </div>

              <div class="alert-meta mt-1">
                ${new Date(r.created_at).toLocaleString()}
              </div>
            </div>

            <div class="d-flex gap-1 ms-2">

              <button
                class="btn btn-sm btn-outline-primary py-0 px-2"
                onclick='viewHistoryReport(${JSON.stringify(r)})'>
                View
              </button>

              <button
                class="btn btn-sm btn-outline-danger py-0 px-2"
                onclick="downloadPdf('${machineId}', ${r.id})">
                <i class="bi bi-file-pdf"></i>
              </button>

            </div>

          </div>
        </div>
      </div>
    `).join('');

  } catch (err) {
    console.error(err);

    container.innerHTML = `
      <div class="text-center py-3 text-danger small">
        Error: ${err.message}
      </div>
    `;
  }
}

function viewHistoryReport(r) {
  document.getElementById('rpt-risk-summary').textContent =
    r.risk_summary || '—';

  document.getElementById('rpt-root-cause').textContent =
    r.root_cause || '—';

  document.getElementById('rpt-recommendations').textContent =
    r.recommendations || '—';

  document.getElementById('rpt-machine-name').textContent =
    document.getElementById('history-machine-select')
      .selectedOptions[0]?.text || '—';

  document.getElementById('rpt-priority-badge').innerHTML = '';
  document.getElementById('rpt-downtime').textContent = '—';
  document.getElementById('rpt-failure-prob').textContent = '—';
  document.getElementById('rpt-failure-window').textContent = '—';
  document.getElementById('rpt-anomalies').innerHTML = '';

  document.getElementById('report-display')
    .classList.remove('d-none');

  document.getElementById('report-display')
    .scrollIntoView({ behavior: 'smooth' });
}

loadMachines();