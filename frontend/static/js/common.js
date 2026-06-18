// EdgeGen Predict — Common JS

const API = ''; // Same origin; set to backend URL if needed

function getToken() {
  return localStorage.getItem('edgegen_token');
}

function getUser() {
  try {
    return JSON.parse(localStorage.getItem('edgegen_user'));
  } catch {
    return null;
  }
}

function logout() {
  localStorage.removeItem('edgegen_token');
  localStorage.removeItem('edgegen_user');
  window.location.href = 'login.html';
}

// =========================
// Auth Guard
// =========================
(function authGuard() {
  if (!getToken()) {
    window.location.href = 'login.html';
  }
})();

// =========================
// API Helper
// =========================
async function apiFetch(path, options = {}) {
  const token = getToken();

  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(API + path, {
    ...options,
    headers
  });

  if (response.status === 401) {
    logout();
    return null;
  }

  if (!response.ok) {
    const err = await response
      .json()
      .catch(() => ({ detail: 'Request failed' }));

    throw new Error(err.detail || 'API error');
  }

  return response.json();
}

// =========================
// User Info
// =========================
(function loadUserInfo() {
  const user = getUser();
  const el = document.getElementById('user-info');

  if (el && user) {
    el.innerHTML = `
      <i class="bi bi-person-circle me-1"></i>
      ${user.username}
      <span class="ms-1 badge bg-secondary">${user.role}</span>
    `;
  }
})();

// =========================
// Alert Badge
// =========================
async function loadAlertBadge() {
  try {
    const data = await apiFetch('/api/alerts/summary');

    const badge = document.getElementById('alert-badge');

    if (
      badge &&
      data &&
      data.total_unacknowledged > 0
    ) {
      badge.textContent = data.total_unacknowledged;
      badge.classList.remove('d-none');
    }
  } catch (err) {
    console.warn('Failed to load alert badge:', err);
  }
}

loadAlertBadge();

// =========================
// Chart Defaults
// SAFE ON PAGES WITHOUT CHART.JS
// =========================

const HAS_CHART =
  typeof window !== 'undefined' &&
  typeof window.Chart !== 'undefined';

if (HAS_CHART) {
  Chart.defaults.color = '#6c757d';
  Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
  Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
  Chart.defaults.font.size = 11;
}

const CHART_COLORS = [
  '#0d6efd',
  '#2ecc71',
  '#ffc107',
  '#e74c3c',
  '#a29bfe',
  '#74b9ff'
];

const GRADIENT_BLUE = (ctx) => {
  const g = ctx.createLinearGradient(0, 0, 0, 200);
  g.addColorStop(0, 'rgba(13,110,253,0.3)');
  g.addColorStop(1, 'rgba(13,110,253,0)');
  return g;
};

const GRADIENT_GREEN = (ctx) => {
  const g = ctx.createLinearGradient(0, 0, 0, 200);
  g.addColorStop(0, 'rgba(46,204,113,0.3)');
  g.addColorStop(1, 'rgba(46,204,113,0)');
  return g;
};

const GRADIENT_RED = (ctx) => {
  const g = ctx.createLinearGradient(0, 0, 0, 200);
  g.addColorStop(0, 'rgba(231,76,60,0.3)');
  g.addColorStop(1, 'rgba(231,76,60,0)');
  return g;
};

// =========================
// Line Chart Helper
// =========================
function makeLineChart(id, labels, datasets, opts = {}) {

  if (!HAS_CHART) {
    console.warn('Chart.js not loaded');
    return null;
  }

  const ctx = document.getElementById(id);

  if (!ctx) {
    return null;
  }

  if (ctx._chart) {
    ctx._chart.destroy();
  }

  const chart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets
    },
    options: {
      responsive: true,
      animation: {
        duration: 400
      },
      plugins: {
        legend: {
          display: datasets.length > 1,
          labels: {
            boxWidth: 10,
            padding: 10
          }
        },
        tooltip: {
          mode: 'index',
          intersect: false
        }
      },
      scales: {
        x: {
          grid: {
            color: 'rgba(255,255,255,0.04)'
          },
          ticks: {
            maxTicksLimit: 8,
            maxRotation: 0
          }
        },
        y: {
          grid: {
            color: 'rgba(255,255,255,0.04)'
          },
          ...(opts.yAxis || {})
        }
      },
      ...(opts.extra || {})
    }
  });

  ctx._chart = chart;
  return chart;
}

// =========================
// Doughnut Chart Helper
// =========================
function makeDoughnutChart(id, labels, data, colors) {

  if (!HAS_CHART) {
    console.warn('Chart.js not loaded');
    return null;
  }

  const ctx = document.getElementById(id);

  if (!ctx) {
    return null;
  }

  if (ctx._chart) {
    ctx._chart.destroy();
  }

  const chart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [
        {
          data,
          backgroundColor: colors,
          borderWidth: 2,
          borderColor: '#111630'
        }
      ]
    },
    options: {
      responsive: true,
      cutout: '70%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            boxWidth: 10,
            padding: 12
          }
        }
      }
    }
  });

  ctx._chart = chart;
  return chart;
}

// =========================
// Health Score Color
// =========================
function healthColor(score) {
  if (score >= 75) return '#2ecc71';
  if (score >= 45) return '#f39c12';
  return '#e74c3c';
}

// =========================
// Status Badge
// =========================
function statusBadge(status) {
  const map = {
    healthy:
      '<span class="status-badge status-healthy">● Healthy</span>',

    warning:
      '<span class="status-badge status-warning">▲ Warning</span>',

    critical:
      '<span class="status-badge status-critical">✕ Critical</span>',

    offline:
      '<span class="status-badge status-offline">○ Offline</span>'
  };

  return map[status] || map.offline;
}

// =========================
// Priority Badge
// =========================
function priorityBadge(priority) {
  const map = {
    immediate:
      '<span class="badge bg-danger fs-6 px-3 py-2">🚨 Immediate</span>',

    high:
      '<span class="badge bg-warning text-dark fs-6 px-3 py-2">⚠️ High</span>',

    medium:
      '<span class="badge bg-primary fs-6 px-3 py-2">ℹ️ Medium</span>',

    low:
      '<span class="badge bg-success fs-6 px-3 py-2">✓ Low</span>'
  };

  return map[priority] || map.medium;
}

// =========================
// Time Helpers
// =========================
function timeAgo(dateStr) {
  const diff = (Date.now() - new Date(dateStr)) / 1000;

  if (diff < 60) {
    return `${Math.floor(diff)}s ago`;
  }

  if (diff < 3600) {
    return `${Math.floor(diff / 60)}m ago`;
  }

  if (diff < 86400) {
    return `${Math.floor(diff / 3600)}h ago`;
  }

  return `${Math.floor(diff / 86400)}d ago`;
}

function formatTs(ts) {
  const d = new Date(ts);

  return d.toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit'
  });
}