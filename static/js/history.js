/**
 * UI-07: Màn hình Lịch sử & Xuất báo cáo (History)
 */

const HistoryModule = {
  billsList: [],

  async loadData() {
    const fromMonth = document.getElementById('hist-from-month')?.value || '';
    const toMonth = document.getElementById('hist-to-month')?.value || '';
    const status = document.getElementById('hist-status-filter')?.value || '';

    const tbody = document.getElementById('history-table-body');
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4"><div class="spinner-border text-primary"></div></td></tr>`;
    }

    try {
      let url = `/api/bills?`;
      if (fromMonth) url += `from=${fromMonth}&`;
      if (toMonth) url += `to=${toMonth}&`;
      if (status) url += `status=${status}&`;

      const res = await App.api(url);
      this.billsList = res.data || [];
      this.renderTable(this.billsList);
    } catch (err) {
      console.error("Error loading history:", err);
      App.toast(`Lỗi tải lịch sử: ${err.message}`, 'danger');
    }
  },

  renderTable(bills) {
    const tbody = document.getElementById('history-table-body');
    if (!tbody) return;

    if (!bills || bills.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-clock-history"></i></div>
            <div class="empty-state-text">Không tìm thấy hóa đơn nào trong khoảng thời gian đã chọn</div>
            <button class="btn-secondary-custom" onclick="HistoryModule.resetFilters()">
              <i class="bi bi-arrow-counterclockwise"></i> Xóa bộ lọc
            </button>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = bills.map(b => `
      <tr>
        <td><strong>#BILL-${b.bill_id}</strong></td>
        <td><strong>${b.month_display}</strong></td>
        <td><strong class="text-primary">${App.formatCurrency(b.total_amount)}</strong></td>
        <td>
          <span class="badge-custom badge-${b.status}">
            ${b.status === 'finalized' ? 'Đã chốt' : (b.status === 'cancelled' ? 'Đã hủy' : 'Nháp')}
          </span>
        </td>
        <td>${App.formatDate(b.created_at)}</td>
        <td>${b.finalized_at ? App.formatDate(b.finalized_at) : '<span class="text-muted">—</span>'}</td>
        <td>
          <button class="btn-primary-custom" style="padding: 4px 10px; font-size: 12px;" onclick="HistoryModule.viewBill('${b.month_str}')">
            <i class="bi bi-eye"></i> Xem chi tiết
          </button>
        </td>
      </tr>
    `).join('');
  },

  viewBill(monthStr) {
    App.currentMonth = monthStr;
    const picker = document.getElementById('global-month-picker');
    if (picker) picker.value = monthStr;
    App.switchTab('bills');
  },

  resetFilters() {
    const fromEl = document.getElementById('hist-from-month');
    const toEl = document.getElementById('hist-to-month');
    const statusEl = document.getElementById('hist-status-filter');
    if (fromEl) fromEl.value = '';
    if (toEl) toEl.value = '';
    if (statusEl) statusEl.value = '';
    this.loadData();
  },

  exportCSV() {
    const fromMonth = document.getElementById('hist-from-month')?.value || '';
    const toMonth = document.getElementById('hist-to-month')?.value || '';
    let url = `/api/export/csv?`;
    if (fromMonth) url += `from=${fromMonth}&`;
    if (toMonth) url += `to=${toMonth}&`;
    window.location.href = url;
  },

  exportExcel() {
    const fromMonth = document.getElementById('hist-from-month')?.value || '';
    const toMonth = document.getElementById('hist-to-month')?.value || '';
    let url = `/api/export/excel?`;
    if (fromMonth) url += `from=${fromMonth}&`;
    if (toMonth) url += `to=${toMonth}&`;
    window.location.href = url;
  }
};
