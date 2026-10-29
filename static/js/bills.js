/**
 * UI-04: Hóa đơn & Chia tiền (Bills & Splitting)
 */

const Bills = {
  currentBillData: null,

  async loadData() {
    const month = App.currentMonth;
    const container = document.getElementById('bill-content-wrapper');
    if (container) {
      container.style.opacity = '0.5';
    }

    try {
      const res = await App.api(`/api/bills?month=${month}`);
      this.currentBillData = res.data;
      this.renderBill();
    } catch (err) {
      console.error("Error loading bill:", err);
      App.toast(`Lỗi tải hóa đơn: ${err.message}`, 'danger');
    } finally {
      if (container) container.style.opacity = '1';
    }
  },

  renderBill() {
    const billData = this.currentBillData;

    // Header info
    const monthEl = document.getElementById('bill-month-title');
    const totalEl = document.getElementById('bill-total-badge');
    const statusEl = document.getElementById('bill-status-badge');
    const membersCountEl = document.getElementById('bill-eligible-count');

    if (monthEl) monthEl.textContent = `Hóa đơn tháng ${App.formatMonth(App.currentMonth)}`;

    if (!billData || !billData.bill) {
      if (totalEl) totalEl.textContent = '0 đ';
      if (statusEl) {
        statusEl.className = 'badge-custom badge-draft';
        statusEl.textContent = 'Chưa tạo';
      }
      if (membersCountEl) membersCountEl.textContent = '0 người';
      this.renderBreakdown([]);
      this.renderAllocations([]);
      this.updateActionButtons('none');
      return;
    }

    const { bill, expenses, allocations, eligible_count } = billData;

    if (totalEl) totalEl.textContent = App.formatCurrency(bill.total_amount);
    if (membersCountEl) membersCountEl.textContent = `${eligible_count} người`;

    if (statusEl) {
      if (bill.status === 'finalized') {
        statusEl.className = 'badge-custom badge-finalized';
        statusEl.innerHTML = '<i class="bi bi-lock-fill me-1"></i>Đã chốt';
      } else if (bill.status === 'cancelled') {
        statusEl.className = 'badge-custom badge-cancelled';
        statusEl.textContent = 'Đã hủy';
      } else {
        statusEl.className = 'badge-custom badge-draft';
        statusEl.innerHTML = '<i class="bi bi-pencil-fill me-1"></i>Nháp';
      }
    }

    this.renderBreakdown(expenses || []);
    this.renderAllocations(allocations || []);
    this.updateActionButtons(bill.status);
  },

  renderBreakdown(expenses) {
    const tbody = document.getElementById('bill-breakdown-body');
    const totalRow = document.getElementById('bill-breakdown-total');
    if (!tbody) return;

    if (!expenses || expenses.length === 0) {
      tbody.innerHTML = `<tr><td colspan="3" class="text-center py-3 text-muted">Chưa có khoản chi nào trong hóa đơn này</td></tr>`;
      if (totalRow) totalRow.textContent = '0 đ';
      return;
    }

    // Group expenses by category
    const grouped = {};
    let grandTotal = 0;
    expenses.forEach(e => {
      const cat = e.category_name || e.category;
      grouped[cat] = (grouped[cat] || 0) + (e.amount || 0);
      grandTotal += (e.amount || 0);
    });

    tbody.innerHTML = Object.entries(grouped).map(([cat, amt]) => {
      const pct = grandTotal > 0 ? ((amt / grandTotal) * 100).toFixed(1) : 0;
      return `
        <tr>
          <td><strong class="text-primary">${cat}</strong></td>
          <td class="text-end"><strong>${App.formatCurrency(amt)}</strong></td>
          <td class="text-end text-muted">${pct}%</td>
        </tr>
      `;
    }).join('');

    if (totalRow) totalRow.textContent = App.formatCurrency(grandTotal);
  },

  renderAllocations(allocations) {
    const tbody = document.getElementById('bill-allocations-body');
    if (!tbody) return;

    if (!allocations || allocations.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-people"></i></div>
            <div class="empty-state-text">Chưa có dữ liệu phân bổ chia tiền</div>
            <button class="btn-primary-custom" onclick="Bills.calculateAllocations()">
              <i class="bi bi-calculator"></i> Tính tiền & Phân bổ ngay
            </button>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = allocations.map(a => `
      <tr>
        <td>
          <div class="d-flex align-items-center gap-2">
            <div class="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold" style="width: 32px; height: 32px; font-size: 13px;">
              ${a.full_name.charAt(0)}
            </div>
            <div>
              <strong>${a.full_name}</strong>
              ${a.phone ? `<div class="small text-muted">${a.phone}</div>` : ''}
            </div>
          </div>
        </td>
        <td class="text-end"><strong>${App.formatCurrency(a.amount_due)}</strong></td>
        <td class="text-end text-success">${App.formatCurrency(a.amount_paid)}</td>
        <td class="text-end text-danger"><strong>${App.formatCurrency(a.amount_remaining)}</strong></td>
        <td>
          <span class="badge-custom badge-${a.payment_status || 'unpaid'}">
            ${a.payment_status_text || 'Chưa thanh toán'}
          </span>
        </td>
      </tr>
    `).join('');
  },

  updateActionButtons(status) {
    const btnCalc = document.getElementById('btn-bill-calc');
    const btnFinalize = document.getElementById('btn-bill-finalize');
    const btnUnlock = document.getElementById('btn-bill-unlock');
    const btnPrint = document.getElementById('btn-bill-print');

    if (status === 'finalized') {
      if (btnCalc) btnCalc.style.display = 'none';
      if (btnFinalize) btnFinalize.style.display = 'none';
      if (btnUnlock) btnUnlock.style.display = 'inline-flex';
      if (btnPrint) btnPrint.style.display = 'inline-flex';
    } else if (status === 'draft' || status === 'none') {
      if (btnCalc) btnCalc.style.display = 'inline-flex';
      if (btnFinalize) btnFinalize.style.display = 'inline-flex';
      if (btnUnlock) btnUnlock.style.display = 'none';
      if (btnPrint) btnPrint.style.display = 'inline-flex';
    }
  },

  async calculateAllocations() {
    if (!this.currentBillData || !this.currentBillData.bill) {
      // First create bill for current month
      try {
        const createRes = await App.api('/api/bills', {
          method: 'POST',
          body: JSON.stringify({ month: App.currentMonth })
        });
        this.currentBillData = { bill: createRes.data };
      } catch (err) {
        App.toast(err.message, 'danger');
        return;
      }
    }

    const billId = this.currentBillData.bill.bill_id;
    try {
      const res = await App.api(`/api/bills/${billId}/calculate`, { method: 'POST' });
      App.toast('Đã tính toán phân bổ chia đều tiền phòng thành công!', 'success');
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  async finalizeBill() {
    if (!this.currentBillData || !this.currentBillData.bill) {
      App.toast('Chưa có hóa đơn để chốt', 'warning');
      return;
    }

    const bill = this.currentBillData.bill;
    if (!confirm(`Bạn có chắc chắn muốn CHỐT HÓA ĐƠN tháng ${App.formatMonth(App.currentMonth)}? Sau khi chốt, các khoản chi phí và tiền phân bổ sẽ được khóa cố định.`)) {
      return;
    }

    try {
      await App.api(`/api/bills/${bill.bill_id}/finalize`, { method: 'POST' });
      App.toast(`Chốt hóa đơn tháng ${App.formatMonth(App.currentMonth)} thành công!`, 'success');
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  async unlockBill() {
    if (!this.currentBillData || !this.currentBillData.bill) return;
    const bill = this.currentBillData.bill;

    if (!confirm(`Mở khóa hóa đơn tháng ${App.formatMonth(App.currentMonth)}? Hóa đơn sẽ trở về trạng thái Nháp để bạn có thể thêm/sửa chi phí.`)) {
      return;
    }

    try {
      await App.api(`/api/bills/${bill.bill_id}/unlock`, { method: 'POST' });
      App.toast('Đã mở khóa hóa đơn về trạng thái Nháp!', 'info');
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  printReceipt() {
    window.print();
  }
};
