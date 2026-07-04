// ─── Notification Polling ────────────────────────────────────────
function updateNotifCount() {
  fetch('/accounts/notifications/count/')
    .then(r => r.json())
    .then(data => {
      const badge = document.getElementById('notif-count');
      if (badge) {
        if (data.count > 0) {
          badge.textContent = data.count;
          badge.style.display = 'flex';
        } else {
          badge.style.display = 'none';
        }
      }
    })
    .catch(() => {});
}

// Poll every 30 seconds
updateNotifCount();
setInterval(updateNotifCount, 30000);

// ─── Auto-dismiss Alerts ─────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const alerts = document.querySelectorAll('.alert[data-auto-dismiss]');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.5s, transform 0.5s';
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-10px)';
      setTimeout(() => alert.remove(), 500);
    }, 4000);
  });
});

// ─── Active Nav Highlight ─────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const currentPath = window.location.pathname;
  const navItems = Array.from(document.querySelectorAll('.nav-item'));
  const exactMatch = navItems.find(item => item.getAttribute('href') === currentPath);
  const prefixMatch = navItems.find(item => {
    const href = item.getAttribute('href');
    return item.dataset.navMatch === 'prefix' && href && href !== '/' && currentPath.startsWith(href);
  });
  const activeItem = exactMatch || prefixMatch;
  if (activeItem) activeItem.classList.add('active');
});

// ─── Status Update via AJAX ───────────────────────────────────────
function updateTaskStatus(taskId, status) {
  const form = document.getElementById('status-update-form');
  if (form) form.submit();
}

// ─── Mobile Sidebar Toggle ────────────────────────────────────────
function toggleSidebar() {
  const sidebar = document.querySelector('.sidebar');
  sidebar.classList.toggle('open');
}

// ─── Confirm Delete ───────────────────────────────────────────────
function confirmDelete(message) {
  return confirm(message || 'Are you sure you want to delete this?');
}

// ─── Chart.js Helpers ─────────────────────────────────────────────
window.chartDefaults = {
  color: '#64748b',
  borderColor: 'rgba(0,0,0,0.05)',
  gridColor: 'rgba(0,0,0,0.03)',
  fontFamily: 'Inter, sans-serif',
};

function createDonutChart(canvasId, labels, data, colors) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: data,
        backgroundColor: colors,
        borderColor: 'rgba(0,0,0,0.3)',
        borderWidth: 2,
        hoverOffset: 8,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: { color: '#475569', font: { family: 'Inter', size: 12 }, padding: 16 }
        },
        tooltip: {
          backgroundColor: 'rgba(255,255,255,0.95)',
          borderColor: 'rgba(0,0,0,0.1)',
          borderWidth: 1,
          titleColor: '#0f172a',
          bodyColor: '#475569',
        }
      },
      cutout: '72%',
    }
  });
}

function createBarChart(canvasId, labels, datasets) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: { color: '#475569', font: { family: 'Inter', size: 12 } }
        },
        tooltip: {
          backgroundColor: 'rgba(255,255,255,0.95)',
          borderColor: 'rgba(0,0,0,0.1)',
          borderWidth: 1,
          titleColor: '#0f172a',
          bodyColor: '#475569',
        }
      },
      scales: {
        x: {
          ticks: { color: '#64748b', font: { family: 'Inter' } },
          grid: { color: 'rgba(0,0,0,0.03)' },
        },
        y: {
          ticks: { color: '#64748b', font: { family: 'Inter' }, stepSize: 1 },
          grid: { color: 'rgba(0,0,0,0.03)' },
          beginAtZero: true,
        }
      },
      barThickness: 28,
      borderRadius: 6,
    }
  });
}
