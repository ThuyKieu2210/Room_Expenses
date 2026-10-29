/**
 * UI-03: Quản lý chi phí (Expenses)
 */

const Expenses = {
  expensesList: [],
  currentBill: null,
  editingExpenseId: null,

  async loadData() {
    const month = App.currentMonth;
    const cat = document.getElementById('expense-cat-filter')?.value || '';
    const noteKw = document.getElementById('expense-search-input')?.value.toLowerCase() || '';

    const tbody = document.getElementById('expenses-table-body');
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4"><div class="spinner-border text-primary"></div></td></tr>`;
    }

    try {
      // 1. Get bill for this month to check status
      const billRes = await App.api(`/api/bills?month=${month}`);
      this.currentBill = billRes.data ? billRes.data.bill : null;

      // Update bill status badge in expense header
      const statusBadge = document.getElementById('expense-bill-status-badge');
      if (statusBadge) {
        if (!this.currentBill) {
          statusBadge.className = 'badge-custom badge-draft';
          statusBadge.textContent = 'Chưa tạo hóa đơn';
        } else if (this.currentBill.status === 'finalized') {
          statusBadge.className = 'badge-custom badge-finalized';
          statusBadge.innerHTML = '<i class="bi bi-lock-fill me-1"></i>Đã chốt';
        } else if (this.currentBill.status === 'cancelled') {
          statusBadge.className = 'badge-custom badge-cancelled';
          statusBadge.textContent = 'Đã hủy';
        } else {
          statusBadge.className = 'badge-custom badge-draft';
          statusBadge.innerHTML = '<i class="bi bi-pencil-fill me-1"></i>Nháp';
        }
      }

      // 2. Get expenses list
      let url = `/api/expenses?month=${month}`;
      if (cat) url += `&category=${encodeURIComponent(cat)}`;

      const expRes = await App.api(url);
      let items = expRes.data || [];

      if (noteKw) {
        items = items.filter(e => (e.note && e.note.toLowerCase().includes(noteKw)) || e.category_name.toLowerCase().includes(noteKw));
      }

      this.expensesList = items;
      this.renderSummary(items);
      this.renderTable(items);
    } catch (err) {
      console.error("Error loading expenses:", err);
      App.toast(`Lỗi khi tải chi phí: ${err.message}`, 'danger');
    }
  },

  renderSummary(expenses) {
    const totalEl = document.getElementById('exp-sum-total');
    const countEl = document.getElementById('exp-sum-count');
    const maxEl = document.getElementById('exp-sum-max');

    const total = expenses.reduce((acc, e) => acc + (e.amount || 0), 0);
    const count = expenses.length;
    const maxVal = count > 0 ? Math.max(...expenses.map(e => e.amount || 0)) : 0;

    if (totalEl) totalEl.textContent = App.formatCurrency(total);
    if (countEl) countEl.textContent = `${count} khoản`;
    if (maxEl) maxEl.textContent = App.formatCurrency(maxVal);
  },

  renderTable(expenses) {
    const tbody = document.getElementById('expenses-table-body');
    if (!tbody) return;

    if (!expenses || expenses.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="8" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-receipt"></i></div>
            <div class="empty-state-text">Chưa có khoản chi nào trong tháng ${App.formatMonth(App.currentMonth)}</div>
            <button class="btn-primary-custom" onclick="Expenses.openAddModal()">
              <i class="bi bi-plus-lg"></i> Thêm khoản chi mới
            </button>
          </td>
        </tr>
      `;
      return;
    }

    const isLocked = this.currentBill && this.currentBill.status === 'finalized';

    tbody.innerHTML = expenses.map(e => `
      <tr>
        <td><strong>${App.formatMonth(e.billing_month || App.currentMonth)}</strong></td>
        <td>
          <span class="d-inline-flex align-items-center gap-2">
            <i class="bi bi-tag-fill text-primary"></i>
            <strong>${e.category_name}</strong>
          </span>
        </td>
        <td><strong class="text-primary">${App.formatCurrency(e.amount)}</strong></td>
        <td>${e.old_reading !== null ? e.old_reading : '<span class="text-muted">—</span>'}</td>
        <td>${e.new_reading !== null ? e.new_reading : '<span class="text-muted">—</span>'}</td>
        <td>${e.unit_price ? App.formatCurrency(e.unit_price) : '<span class="text-muted">—</span>'}</td>
        <td>${e.note || '<span class="text-muted">—</span>'}</td>
        <td>
          ${isLocked ? `
            <span class="text-muted small" title="Hóa đơn đã chốt không thể sửa trực tiếp">
              <i class="bi bi-lock-fill"></i> Đã khóa
            </span>
          ` : `
            <button class="btn-action-icon" title="Chỉnh sửa" onclick="Expenses.openEditModal(${e.expense_id})">
              <i class="bi bi-pencil-square"></i>
            </button>
            <button class="btn-action-icon danger" title="Xóa" onclick="Expenses.confirmDelete(${e.expense_id})">
              <i class="bi bi-trash"></i>
            </button>
          `}
        </td>
      </tr>
    `).join('');
  },

  openAddModal() {
    if (this.currentBill && this.currentBill.status === 'finalized') {
      App.toast('Hóa đơn tháng này đã được chốt. Vui lòng mở khóa hóa đơn tại trang "Hóa đơn & Chia tiền" trước khi thêm khoản chi mới.', 'warning');
      return;
    }

    this.editingExpenseId = null;
    document.getElementById('expense-modal-title').textContent = 'Thêm khoản chi mới';
    document.getElementById('expense-form').reset();
    document.getElementById('exp-month-input').value = App.currentMonth;
    document.getElementById('calc-proposal-box').style.display = 'none';
    this.clearErrors();

    const modal = new bootstrap.Modal(document.getElementById('expenseModal'));
    modal.show();
  },

  openEditModal(expenseId) {
    const e = this.expensesList.find(item => item.expense_id === expenseId);
    if (!e) return;

    this.editingExpenseId = expenseId;
    document.getElementById('expense-modal-title').textContent = 'Sửa khoản chi';
    document.getElementById('exp-month-input').value = App.currentMonth;
    document.getElementById('exp-category').value = e.category;
    document.getElementById('exp-amount').value = Math.round(e.amount);
    document.getElementById('exp-old-reading').value = e.old_reading !== null ? e.old_reading : '';
    document.getElementById('exp-new-reading').value = e.new_reading !== null ? e.new_reading : '';
    document.getElementById('exp-unit-price').value = e.unit_price !== null ? Math.round(e.unit_price) : '';
    document.getElementById('exp-note').value = e.note || '';
    document.getElementById('calc-proposal-box').style.display = 'none';
    this.clearErrors();

    const modal = new bootstrap.Modal(document.getElementById('expenseModal'));
    modal.show();
  },

  clearErrors() {
    document.querySelectorAll('.form-text-error').forEach(el => el.style.display = 'none');
  },

  showError(fieldId, msg) {
    const errEl = document.getElementById(`${fieldId}-error`);
    if (errEl) {
      errEl.textContent = msg;
      errEl.style.display = 'block';
    }
  },

  // Auto calculation suggestion for electricity / water
  onReadingChange() {
    const oldR = parseFloat(document.getElementById('exp-old-reading').value);
    const newR = parseFloat(document.getElementById('exp-new-reading').value);
    const unitPrice = parseFloat(document.getElementById('exp-unit-price').value);
    const box = document.getElementById('calc-proposal-box');
    const textEl = document.getElementById('calc-proposal-text');

    if (!isNaN(oldR) && !isNaN(newR) && !isNaN(unitPrice) && newR >= oldR && unitPrice > 0) {
      const consumption = newR - oldR;
      const proposed = Math.round(consumption * unitPrice);
      textEl.innerHTML = `Gợi ý: Sử dụng <strong>${consumption}</strong> đơn vị × <strong>${App.formatCurrency(unitPrice)}</strong> = <strong>${App.formatCurrency(proposed)}</strong>`;
      box.style.display = 'flex';
      box.setAttribute('data-proposed-amount', proposed);
    } else {
      box.style.display = 'none';
    }
  },

  applyProposedAmount() {
    const box = document.getElementById('calc-proposal-box');
    const proposed = box.getAttribute('data-proposed-amount');
    if (proposed) {
      document.getElementById('exp-amount').value = proposed;
      box.style.display = 'none';
      App.toast('Đã áp dụng số tiền tính toán tự động!', 'info');
    }
  },

  async saveExpense() {
    this.clearErrors();
    const month = document.getElementById('exp-month-input').value;
    const category = document.getElementById('exp-category').value;
    const amountVal = document.getElementById('exp-amount').value.trim();
    const oldR = document.getElementById('exp-old-reading').value.trim();
    const newR = document.getElementById('exp-new-reading').value.trim();
    const unitPrice = document.getElementById('exp-unit-price').value.trim();
    const note = document.getElementById('exp-note').value.trim();

    let hasError = false;
    if (!category) {
      this.showError('exp-category', 'Vui lòng chọn loại chi phí');
      hasError = true;
    }
    if (amountVal === '' || isNaN(amountVal) || Number(amountVal) < 0) {
      this.showError('exp-amount', 'Số tiền không được để trống hoặc âm');
      hasError = true;
    }

    if (oldR !== '' && newR !== '' && Number(newR) < Number(oldR)) {
      this.showError('exp-new-reading', 'Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ');
      hasError = true;
    }

    if (hasError) return;

    const payload = {
      month: month,
      category: category,
      amount: Number(amountVal),
      old_reading: oldR !== '' ? Number(oldR) : null,
      new_reading: newR !== '' ? Number(newR) : null,
      unit_price: unitPrice !== '' ? Number(unitPrice) : null,
      note: note || null
    };

    try {
      if (this.editingExpenseId) {
        await App.api(`/api/expenses/${this.editingExpenseId}`, {
          method: 'PUT',
          body: JSON.stringify(payload)
        });
        App.toast('Cập nhật khoản chi thành công!', 'success');
      } else {
        await App.api('/api/expenses', {
          method: 'POST',
          body: JSON.stringify(payload)
        });
        App.toast('Thêm khoản chi mới thành công!', 'success');
      }

      bootstrap.Modal.getInstance(document.getElementById('expenseModal')).hide();
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  async confirmDelete(expenseId) {
    if (!confirm('Bạn có chắc chắn muốn xóa khoản chi này?')) return;
    try {
      await App.api(`/api/expenses/${expenseId}`, { method: 'DELETE' });
      App.toast('Đã xóa khoản chi thành công!', 'success');
      this.loadData();
    } catch (err) {
      App.toast(`Không thể xóa: ${err.message}`, 'danger');
    }
  }
};
