/**
 * UI-05: Màn hình Thanh toán (Payments)
 */

const Payments = {
  allocations: [],
  historyList: [],
  selectedAlloc: null,

  async loadData() {
    const month = App.currentMonth;
    const statusFilter = document.getElementById('payment-status-filter')?.value || '';
    const search = document.getElementById('payment-search-input')?.value.toLowerCase() || '';

    try {
      // 1. Fetch bill & allocations for debt status
      const billRes = await App.api(`/api/bills?month=${month}`);
      let allocs = billRes.data && billRes.data.allocations ? billRes.data.allocations : [];

      if (statusFilter) {
        allocs = allocs.filter(a => a.payment_status === statusFilter);
      }
      if (search) {
        allocs = allocs.filter(a => a.full_name.toLowerCase().includes(search) || (a.phone && a.phone.includes(search)));
      }

      this.allocations = allocs;
      this.renderSummary(billRes.data ? billRes.data.allocations : []);
      this.renderAllocationsTable(allocs);

      // 2. Fetch payment transactions history
      const histRes = await App.api(`/api/payments?month=${month}`);
      this.historyList = histRes.data || [];
      this.renderHistoryTable(this.historyList);
    } catch (err) {
      console.error("Error loading payments:", err);
      App.toast(`Lỗi khi tải thông tin thanh toán: ${err.message}`, 'danger');
    }
  },

  renderSummary(allAllocs) {
    const totalDueEl = document.getElementById('pay-stat-due');
    const totalPaidEl = document.getElementById('pay-stat-paid');
    const totalRemEl = document.getElementById('pay-stat-rem');

    const totalDue = allAllocs.reduce((acc, a) => acc + (a.amount_due || 0), 0);
    const totalPaid = allAllocs.reduce((acc, a) => acc + (a.amount_paid || 0), 0);
    const totalRem = allAllocs.reduce((acc, a) => acc + (a.amount_remaining || 0), 0);

    if (totalDueEl) totalDueEl.textContent = App.formatCurrency(totalDue);
    if (totalPaidEl) totalPaidEl.textContent = App.formatCurrency(totalPaid);
    if (totalRemEl) totalRemEl.textContent = App.formatCurrency(totalRem);
  },

  renderAllocationsTable(allocs) {
    const tbody = document.getElementById('payments-alloc-body');
    if (!tbody) return;

    if (!allocs || allocs.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-wallet2"></i></div>
            <div class="empty-state-text">Không có dữ liệu phân bổ thanh toán trong tháng ${App.formatMonth(App.currentMonth)}</div>
            <button class="btn-primary-custom" onclick="App.switchTab('bills')">
              <i class="bi bi-receipt"></i> Đến trang Hóa đơn để phân bổ
            </button>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = allocs.map(a => `
      <tr>
        <td>
          <div class="d-flex align-items-center gap-2">
            <div class="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold" style="width: 32px; height: 32px; font-size: 13px;">
              ${a.full_name.charAt(0)}
            </div>
            <strong>${a.full_name}</strong>
          </div>
        </td>
        <td><strong>${App.formatMonth(App.currentMonth)}</strong></td>
        <td><strong>${App.formatCurrency(a.amount_due)}</strong></td>
        <td class="text-success">${App.formatCurrency(a.amount_paid)}</td>
        <td class="text-danger"><strong>${App.formatCurrency(a.amount_remaining)}</strong></td>
        <td>
          <span class="badge-custom badge-${a.payment_status || 'unpaid'}">
            ${a.payment_status_text || 'Chưa đóng'}
          </span>
        </td>
        <td>
          ${a.amount_remaining > 0 && a.allocation_id ? `
            <button class="btn-primary-custom" style="padding: 5px 12px; font-size: 13px;" onclick="Payments.openRecordModal(${a.allocation_id})">
              <i class="bi bi-cash-coin"></i> Thu tiền
            </button>
          ` : (a.amount_remaining <= 0 ? `
            <span class="text-success small fw-bold"><i class="bi bi-check-circle-fill me-1"></i>Đã đủ</span>
          ` : `
            <span class="text-muted small">Cần chốt hóa đơn</span>
          `)}
        </td>
      </tr>
    `).join('');
  },

  renderHistoryTable(history) {
    const tbody = document.getElementById('payments-history-body');
    if (!tbody) return;

    if (!history || history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">Chưa có giao dịch thanh toán nào được ghi nhận trong tháng này</td></tr>`;
      return;
    }

    tbody.innerHTML = history.map(p => `
      <tr>
        <td><strong>#TX-${p.payment_id}</strong></td>
        <td><strong>${p.full_name}</strong></td>
        <td>${App.formatMonth(p.billing_month)}</td>
        <td><strong class="text-success">+${App.formatCurrency(p.amount_paid)}</strong></td>
        <td>${App.formatDateTime(p.payment_date)}</td>
        <td>${p.note || '<span class="text-muted">—</span>'}</td>
        <td>
          <button class="btn-action-icon danger" title="Xóa giao dịch" onclick="Payments.confirmDeletePayment(${p.payment_id})">
            <i class="bi bi-trash"></i>
          </button>
        </td>
      </tr>
    `).join('');
  },

  openRecordModal(allocId) {
    const alloc = this.allocations.find(a => a.allocation_id === allocId);
    if (!alloc) return;

    this.selectedAlloc = alloc;
    document.getElementById('pay-member-name').textContent = alloc.full_name;
    document.getElementById('pay-amount-due').textContent = App.formatCurrency(alloc.amount_due);
    document.getElementById('pay-amount-paid').textContent = App.formatCurrency(alloc.amount_paid);
    document.getElementById('pay-amount-rem').textContent = App.formatCurrency(alloc.amount_remaining);

    document.getElementById('pay-amount-input').value = Math.round(alloc.amount_remaining);
    document.getElementById('pay-date-input').value = new Date().toISOString().slice(0, 16);
    document.getElementById('pay-note-input').value = `Thanh toán tiền phòng tháng ${App.formatMonth(App.currentMonth)}`;
    document.getElementById('pay-amount-error').style.display = 'none';

    const modal = new bootstrap.Modal(document.getElementById('paymentModal'));
    modal.show();
  },

  payFullRemaining() {
    if (this.selectedAlloc) {
      document.getElementById('pay-amount-input').value = Math.round(this.selectedAlloc.amount_remaining);
    }
  },

  async submitPayment() {
    const alloc = this.selectedAlloc;
    if (!alloc) return;

    const amountVal = document.getElementById('pay-amount-input').value.trim();
    const dateVal = document.getElementById('pay-date-input').value;
    const noteVal = document.getElementById('pay-note-input').value.trim();
    const errEl = document.getElementById('pay-amount-error');

    if (!amountVal || isNaN(amountVal) || Number(amountVal) <= 0) {
      errEl.textContent = 'Số tiền thanh toán phải lớn hơn 0';
      errEl.style.display = 'block';
      return;
    }

    if (Number(amountVal) > alloc.amount_remaining) {
      errEl.textContent = `Số tiền không được vượt quá số tiền còn thiếu (${App.formatCurrency(alloc.amount_remaining)})`;
      errEl.style.display = 'block';
      return;
    }

    errEl.style.display = 'none';

    try {
      await App.api('/api/payments', {
        method: 'POST',
        body: JSON.stringify({
          allocation_id: alloc.allocation_id,
          amount_paid: Number(amountVal),
          payment_date: dateVal,
          note: noteVal || null
        })
      });

      App.toast('Ghi nhận thanh toán thành công!', 'success');
      bootstrap.Modal.getInstance(document.getElementById('paymentModal')).hide();
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  async confirmDeletePayment(paymentId) {
    if (!confirm('Bạn có chắc chắn muốn hủy giao dịch thanh toán này? Số tiền công nợ của thành viên sẽ được cập nhật lại tương ứng.')) {
      return;
    }

    try {
      await App.api(`/api/payments/${paymentId}`, { method: 'DELETE' });
      App.toast('Đã xóa giao dịch thanh toán thành công!', 'success');
      this.loadData();
    } catch (err) {
      App.toast(`Không thể xóa: ${err.message}`, 'danger');
    }
  }
};
