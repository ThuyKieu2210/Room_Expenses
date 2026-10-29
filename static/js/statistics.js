/**
 * UI-06: Thống kê & Phân tích (Analytics & Charts)
 */

const Statistics = {
  chart1: null,
  chart2: null,
  chart3: null,
  statsData: null,

  async loadData() {
    const yearSelect = document.getElementById('stats-year-select');
    const year = yearSelect ? yearSelect.value : new Date().getFullYear();

    const container = document.getElementById('stats-wrapper');
    if (container) container.style.opacity = '0.5';

    try {
      const res = await App.api(`/api/statistics?year=${year}`);
      this.statsData = res.data;
      this.renderMetrics(this.statsData);
      this.renderInsights(this.statsData);
      this.renderCategoryTable(this.statsData);
      this.renderCharts(this.statsData);
      this.updateMatplotlibImages(year);
    } catch (err) {
      console.error("Error loading statistics:", err);
      App.toast(`Lỗi khi tải thống kê: ${err.message}`, 'danger');
    } finally {
      if (container) container.style.opacity = '1';
    }
  },

  renderMetrics(stats) {
    const totalEl = document.getElementById('stat-card-total');
    const avgMonthEl = document.getElementById('stat-card-avg-month');
    const avgMemberEl = document.getElementById('stat-card-avg-member');
    const maxEl = document.getElementById('stat-card-max');
    const growthEl = document.getElementById('stat-card-growth');

    if (!stats || !stats.has_data) {
      if (totalEl) totalEl.textContent = '0 đ';
      if (avgMonthEl) avgMonthEl.textContent = '0 đ';
      if (avgMemberEl) avgMemberEl.textContent = '0 đ';
      if (maxEl) maxEl.textContent = '0 đ';
      if (growthEl) growthEl.textContent = '—';
      return;
    }

    const m = stats.metrics;
    if (totalEl) totalEl.textContent = m.total_formatted;
    if (avgMonthEl) avgMonthEl.textContent = m.avg_monthly_formatted;
    if (avgMemberEl) avgMemberEl.textContent = m.avg_member_formatted;
    if (maxEl) maxEl.textContent = m.max_formatted;

    if (growthEl) {
      if (m.growth_rate_pct !== null) {
        const sign = m.growth_rate_pct > 0 ? '+' : '';
        growthEl.innerHTML = `
          <span class="${m.growth_rate_pct > 0 ? 'text-danger' : 'text-success'} fw-bold">
            ${sign}${m.growth_rate_pct}%
          </span>
          <div class="small text-muted mt-1">(${m.growth_formatted})</div>
        `;
      } else {
        growthEl.innerHTML = `<span class="text-muted">Chưa đủ dữ liệu so sánh</span>`;
      }
    }
  },

  renderInsights(stats) {
    const box = document.getElementById('stats-insights-box');
    if (!box) return;

    if (!stats || !stats.insights || stats.insights.length === 0) {
      box.innerHTML = `<div class="text-muted">Chưa có đủ số liệu hóa đơn đã chốt để đưa ra nhận xét định lượng.</div>`;
      return;
    }

    box.innerHTML = stats.insights.map(item => `
      <div class="d-flex align-items-start gap-3 mb-2">
        <i class="bi bi-lightbulb-fill text-warning mt-1" style="font-size: 16px;"></i>
        <div style="font-size: 14px; line-height: 1.5;">${item}</div>
      </div>
    `).join('');
  },

  renderCategoryTable(stats) {
    const tbody = document.getElementById('stats-category-table-body');
    if (!tbody) return;

    const list = stats && stats.category_summary ? stats.category_summary : [];
    if (list.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center py-3 text-muted">Chưa có dữ liệu chi phí</td></tr>`;
      return;
    }

    tbody.innerHTML = list.map(c => `
      <tr>
        <td><strong>${c.category_name}</strong></td>
        <td><strong>${c.total_formatted}</strong></td>
        <td>
          <div class="d-flex align-items-center gap-2">
            <div class="progress flex-grow-1" style="height: 6px;">
              <div class="progress-bar bg-primary" role="progressbar" style="width: ${c.percentage}%"></div>
            </div>
            <span class="small fw-bold">${c.percentage}%</span>
          </div>
        </td>
        <td>${c.count} khoản</td>
      </tr>
    `).join('');
  },

  renderCharts(stats) {
    const c1Canvas = document.getElementById('stats-chart-1');
    const c2Canvas = document.getElementById('stats-chart-2');
    const c3Canvas = document.getElementById('stats-chart-3');

    if (!c1Canvas || !c2Canvas || !c3Canvas) return;

    if (this.chart1) this.chart1.destroy();
    if (this.chart2) this.chart2.destroy();
    if (this.chart3) this.chart3.destroy();

    const monthly = (stats && stats.monthly_summary) ? stats.monthly_summary : [];
    const categories = (stats && stats.category_summary) ? stats.category_summary : [];

    const monthsLabels = monthly.map(m => m.month_display);
    const monthsData = monthly.map(m => m.total_amount);

    // Chart 1: Bar
    this.chart1 = new Chart(c1Canvas, {
      type: 'bar',
      data: {
        labels: monthsLabels.length > 0 ? monthsLabels : ['Chưa có'],
        datasets: [{
          label: 'Tổng chi phí (VNĐ)',
          data: monthsData.length > 0 ? monthsData : [0],
          backgroundColor: '#4f46e5',
          borderRadius: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: { label: (ctx) => `Chi phí: ${App.formatCurrency(ctx.parsed.y)}` }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { callback: (v) => v >= 1000000 ? `${v / 1000000} tr` : (v >= 1000 ? `${v / 1000} k` : v) }
          }
        }
      }
    });

    // Chart 2: Donut
    const catLabels = categories.map(c => c.category_name);
    const catValues = categories.map(c => c.total_amount);
    const catColors = ['#4f46e5', '#f59e0b', '#06b6d4', '#10b981', '#8b5cf6'];

    this.chart2 = new Chart(c2Canvas, {
      type: 'doughnut',
      data: {
        labels: catLabels.length > 0 ? catLabels : ['Chưa có'],
        datasets: [{
          data: catValues.length > 0 ? catValues : [1],
          backgroundColor: catValues.length > 0 ? catColors : ['#e2e8f0'],
          borderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom' },
          tooltip: {
            callbacks: { label: (ctx) => catValues.length > 0 ? `${ctx.label}: ${App.formatCurrency(ctx.parsed)}` : 'Trống' }
          }
        },
        cutout: '60%'
      }
    });

    // Chart 3: Line
    this.chart3 = new Chart(c3Canvas, {
      type: 'line',
      data: {
        labels: monthsLabels.length > 0 ? monthsLabels : ['Chưa có'],
        datasets: [{
          label: 'Xu hướng chi phí',
          data: monthsData.length > 0 ? monthsData : [0],
          borderColor: '#8b5cf6',
          backgroundColor: 'rgba(139, 92, 246, 0.1)',
          fill: true,
          tension: 0.35,
          pointRadius: 5,
          pointHoverRadius: 7
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: { label: (ctx) => `Chi phí: ${App.formatCurrency(ctx.parsed.y)}` }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { callback: (v) => v >= 1000000 ? `${v / 1000000} tr` : (v >= 1000 ? `${v / 1000} k` : v) }
          }
        }
      }
    });
  },

  updateMatplotlibImages(year) {
    const timestamp = new Date().getTime();
    const img1 = document.getElementById('mpl-chart-monthly');
    const img2 = document.getElementById('mpl-chart-structure');
    const img3 = document.getElementById('mpl-chart-trend');

    if (img1) img1.src = `/api/charts/monthly.png?year=${year}&t=${timestamp}`;
    if (img2) img2.src = `/api/charts/structure.png?year=${year}&t=${timestamp}`;
    if (img3) img3.src = `/api/charts/trend.png?year=${year}&t=${timestamp}`;
  }
};
