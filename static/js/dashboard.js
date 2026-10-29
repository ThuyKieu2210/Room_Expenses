/**
 * UI-01: Màn hình Tổng quan (Dashboard)
 */

const Dashboard = {
  chartBar: null,
  chartPie: null,

  async loadData() {
    const month = App.currentMonth;
    const year = month.split('-')[0];

    try {
      // 1. Fetch current month bill info & allocations
      const billRes = await App.api(`/api/bills?month=${month}`);
      const billData = billRes.data;

      // 2. Fetch expenses for recent list
      const expRes = await App.api(`/api/expenses?month=${month}`);
      const expenses = expRes.data || [];

      // 3. Fetch yearly stats for charts & insights
      const statsRes = await App.api(`/api/statistics?year=${year}`);
      const statsData = statsRes.data;

      this.renderStatCards(billData);
      this.renderAlerts(billData, statsData);
      this.renderRecentExpenses(expenses);
      this.renderCharts(statsData, month);
    } catch (err) {
      console.error("Dashboard error:", err);
      App.toast(`Không thể tải dữ liệu tổng quan: ${err.message}`, 'danger');
    }
  },

  renderStatCards(billData) {
    const totalEl = document.getElementById('dash-stat-total');
    const membersEl = document.getElementById('dash-stat-members');
    const avgEl = document.getElementById('dash-stat-avg');
    const debtEl = document.getElementById('dash-stat-debt');

    if (!billData || !billData.bill) {
      if (totalEl) totalEl.textContent = '—';
      if (membersEl) membersEl.textContent = '0';
      if (avgEl) avgEl.textContent = '—';
      if (debtEl) debtEl.textContent = '—';
      return;
    }

    const { bill, allocations, eligible_count } = billData;
    const totalAmount = bill.total_amount || 0;
    const memberCount = eligible_count || (allocations ? allocations.length : 0);
    const avgAmount = memberCount > 0 ? Math.round(totalAmount / memberCount) : 0;

    let totalRemaining = 0;
    if (allocations && allocations.length > 0) {
      totalRemaining = allocations.reduce((acc, a) => acc + (a.amount_remaining || 0), 0);
    }

    if (totalEl) totalEl.textContent = App.formatCurrency(totalAmount);
    if (membersEl) membersEl.textContent = `${memberCount} người`;
    if (avgEl) avgEl.textContent = App.formatCurrency(avgAmount);
    if (debtEl) debtEl.textContent = App.formatCurrency(totalRemaining);
  },

  renderAlerts(billData, statsData) {
    const container = document.getElementById('dash-alerts-container');
    if (!container) return;
    container.innerHTML = '';

    const alerts = [];

    // Alert 1: Chưa có hóa đơn tháng này
    if (!billData || !billData.bill) {
      alerts.push({
        type: 'warning',
        icon: 'bi-exclamation-circle-fill',
        text: `Tháng <strong>${App.formatMonth(App.currentMonth)}</strong> chưa có hóa đơn. Nhấn nút <em>"Xem hóa đơn"</em> hoặc <em>"Thêm khoản chi"</em> để bắt đầu ghi chép.`
      });
    } else {
      const bill = billData.bill;
      // Alert 2: Hóa đơn chưa chốt (Nháp)
      if (bill.status === 'draft') {
        alerts.push({
          type: 'info',
          icon: 'bi-info-circle-fill',
          text: `Hóa đơn tháng <strong>${App.formatMonth(App.currentMonth)}</strong> đang ở trạng thái <strong>Nháp</strong>. Bạn có thể kiểm tra chi phí và nhấn Chốt hóa đơn khi hoàn tất.`
        });
      }

      // Alert 3: Còn thành viên chưa thanh toán đủ
      if (billData.allocations && billData.allocations.length > 0) {
        const unpaidCount = billData.allocations.filter(a => a.amount_remaining > 0).length;
        if (unpaidCount > 0) {
          const totalDebt = billData.allocations.reduce((acc, a) => acc + a.amount_remaining, 0);
          alerts.push({
            type: 'warning',
            icon: 'bi-wallet2',
            text: `Còn <strong>${unpaidCount} thành viên</strong> chưa thanh toán đủ tiền phòng với tổng số tiền còn thiếu là <strong>${App.formatCurrency(totalDebt)}</strong>.`
          });
        }
      }
    }

    // Alert 4: Chi phí tháng này tăng so với tháng trước
    if (statsData && statsData.metrics && statsData.metrics.growth_rate_pct !== null) {
      const growth = statsData.metrics.growth_rate_pct;
      if (growth > 0) {
        alerts.push({
          type: 'danger',
          icon: 'bi-graph-up-arrow',
          text: `Chi phí tháng gần nhất đã <strong>tăng ${growth}%</strong> (${statsData.metrics.growth_formatted}) so với tháng liền trước.`
        });
      }
    }

    if (alerts.length === 0) {
      container.innerHTML = `
        <div class="alert-banner success">
          <i class="bi bi-check-circle-fill" style="font-size: 20px;"></i>
          <div>Tất cả các khoản chi phí và tình trạng thanh toán của tháng <strong>${App.formatMonth(App.currentMonth)}</strong> đều đang ổn định!</div>
        </div>
      `;
      return;
    }

    alerts.forEach(al => {
      const div = document.createElement('div');
      div.className = `alert-banner ${al.type}`;
      div.innerHTML = `
        <i class="bi ${al.icon}" style="font-size: 20px;"></i>
        <div>${al.text}</div>
      `;
      container.appendChild(div);
    });
  },

  renderRecentExpenses(expenses) {
    const tbody = document.getElementById('dash-recent-expenses-body');
    if (!tbody) return;

    if (!expenses || expenses.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="6" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-inbox"></i></div>
            <div class="empty-state-text">Chưa có khoản chi nào trong tháng ${App.formatMonth(App.currentMonth)}</div>
            <button class="btn-primary-custom" onclick="Expenses.openAddModal()">
              <i class="bi bi-plus-lg"></i> Thêm khoản chi đầu tiên
            </button>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = expenses.map(e => `
      <tr>
        <td>${App.formatDate(e.created_at)}</td>
        <td><strong>${App.formatMonth(e.billing_month || App.currentMonth)}</strong></td>
        <td>
          <span class="d-inline-flex align-items-center gap-2">
            <i class="bi bi-tag-fill" style="color: var(--primary);"></i>
            ${e.category_name}
          </span>
        </td>
        <td><strong>${App.formatCurrency(e.amount)}</strong></td>
        <td>
          <span class="badge-custom badge-${e.bill_status || 'draft'}">
            ${e.bill_status === 'finalized' ? 'Đã chốt' : (e.bill_status === 'cancelled' ? 'Đã hủy' : 'Nháp')}
          </span>
        </td>
        <td>
          <button class="btn-secondary-custom" style="padding: 4px 10px; font-size: 12px;" onclick="App.switchTab('expenses')">
            Xem chi tiết
          </button>
        </td>
      </tr>
    `).join('');
  },

  renderCharts(statsData, currentMonth) {
    const barCanvas = document.getElementById('dash-bar-chart');
    const pieCanvas = document.getElementById('dash-pie-chart');

    if (!barCanvas || !pieCanvas) return;

    // Monthly Bar Chart
    if (this.chartBar) this.chartBar.destroy();
    if (this.chartPie) this.chartPie.destroy();

    const monthlySummary = (statsData && statsData.monthly_summary) ? statsData.monthly_summary : [];
    const catSummary = (statsData && statsData.category_summary) ? statsData.category_summary : [];

    // Chart 1: Bar
    const barLabels = monthlySummary.map(m => m.month_display);
    const barValues = monthlySummary.map(m => m.total_amount);

    this.chartBar = new Chart(barCanvas, {
      type: 'bar',
      data: {
        labels: barLabels.length > 0 ? barLabels : ['Chưa có dữ liệu'],
        datasets: [{
          label: 'Tổng chi phí (VNĐ)',
          data: barValues.length > 0 ? barValues : [0],
          backgroundColor: '#4f46e5',
          borderRadius: 8,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => `Chi phí: ${App.formatCurrency(ctx.parsed.y)}`
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: (val) => val >= 1000000 ? `${val / 1000000} tr` : (val >= 1000 ? `${val / 1000} k` : val)
            },
            grid: { color: 'rgba(226, 232, 240, 0.6)' }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    });

    // Chart 2: Donut
    const pieLabels = catSummary.map(c => c.category_name);
    const pieValues = catSummary.map(c => c.total_amount);
    const pieColors = ['#4f46e5', '#f59e0b', '#06b6d4', '#10b981', '#8b5cf6'];

    this.chartPie = new Chart(pieCanvas, {
      type: 'doughnut',
      data: {
        labels: pieLabels.length > 0 ? pieLabels : ['Chưa có dữ liệu'],
        datasets: [{
          data: pieValues.length > 0 ? pieValues : [1],
          backgroundColor: pieValues.length > 0 ? pieColors : ['#e2e8f0'],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, padding: 15 } },
          tooltip: {
            callbacks: {
              label: (ctx) => pieValues.length > 0 ? `${ctx.label}: ${App.formatCurrency(ctx.parsed)}` : 'Chưa có dữ liệu'
            }
          }
        },
        cutout: '65%'
      }
    });
  }
};
