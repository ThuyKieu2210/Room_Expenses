/**
 * UI-02: Quản lý thành viên (Members)
 */

const Members = {
  membersList: [],
  editingMemberId: null,

  async loadData() {
    const search = document.getElementById('member-search-input')?.value || '';
    const status = document.getElementById('member-status-filter')?.value || '';

    const tbody = document.getElementById('members-table-body');
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4"><div class="spinner-border text-primary"></div></td></tr>`;
    }

    try {
      let url = `/api/members?`;
      if (search) url += `search=${encodeURIComponent(search)}&`;
      if (status) url += `status=${encodeURIComponent(status)}&`;

      const res = await App.api(url);
      this.membersList = res.data || [];
      this.renderTable(this.membersList);
    } catch (err) {
      console.error("Error loading members:", err);
      App.toast(`Lỗi khi tải thành viên: ${err.message}`, 'danger');
    }
  },

  renderTable(members) {
    const tbody = document.getElementById('members-table-body');
    if (!tbody) return;

    if (!members || members.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <div class="empty-state-icon"><i class="bi bi-people"></i></div>
            <div class="empty-state-text">Không tìm thấy thành viên nào phù hợp</div>
            <button class="btn-primary-custom" onclick="Members.openAddModal()">
              <i class="bi bi-person-plus-fill"></i> Thêm thành viên mới
            </button>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = members.map(m => `
      <tr>
        <td><strong>#${m.member_id}</strong></td>
        <td>
          <div class="d-flex align-items-center gap-2">
            <div class="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold" style="width: 32px; height: 32px; font-size: 13px;">
              ${m.full_name.charAt(0)}
            </div>
            <strong>${m.full_name}</strong>
          </div>
        </td>
        <td>${m.phone ? `<a href="tel:${m.phone}" class="text-decoration-none"><i class="bi bi-telephone me-1"></i>${m.phone}</a>` : '<span class="text-muted">—</span>'}</td>
        <td>${App.formatDate(m.move_in_date)}</td>
        <td>${App.formatDate(m.move_out_date)}</td>
        <td>
          <span class="badge-custom ${m.is_active ? 'badge-active' : 'badge-left'}">
            <i class="bi ${m.is_active ? 'bi-check-circle-fill' : 'bi-dash-circle'}"></i>
            ${m.status_text}
          </span>
        </td>
        <td>
          <button class="btn-action-icon" title="Chỉnh sửa" onclick="Members.openEditModal(${m.member_id})">
            <i class="bi bi-pencil-square"></i>
          </button>
          ${m.is_active ? `
            <button class="btn-action-icon" title="Ghi nhận rời phòng" onclick="Members.openMoveOutModal(${m.member_id}, '${m.full_name}')">
              <i class="bi bi-box-arrow-right"></i>
            </button>
          ` : ''}
          <button class="btn-action-icon danger" title="Xóa thành viên" onclick="Members.confirmDelete(${m.member_id}, '${m.full_name}')">
            <i class="bi bi-trash"></i>
          </button>
        </td>
      </tr>
    `).join('');
  },

  openAddModal() {
    this.editingMemberId = null;
    document.getElementById('member-modal-title').textContent = 'Thêm thành viên mới';
    document.getElementById('member-form').reset();
    document.getElementById('member-move-in').value = new Date().toISOString().slice(0, 10);
    this.clearErrors();
    const modal = new bootstrap.Modal(document.getElementById('memberModal'));
    modal.show();
  },

  openEditModal(memberId) {
    const m = this.membersList.find(item => item.member_id === memberId);
    if (!m) return;
    this.editingMemberId = memberId;
    document.getElementById('member-modal-title').textContent = 'Sửa thông tin thành viên';
    document.getElementById('member-name').value = m.full_name;
    document.getElementById('member-phone').value = m.phone || '';
    document.getElementById('member-move-in').value = m.move_in_date || '';
    document.getElementById('member-move-out').value = m.move_out_date || '';
    this.clearErrors();
    const modal = new bootstrap.Modal(document.getElementById('memberModal'));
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

  async saveMember() {
    this.clearErrors();
    const name = document.getElementById('member-name').value.trim();
    const phone = document.getElementById('member-phone').value.trim();
    const moveIn = document.getElementById('member-move-in').value;
    const moveOut = document.getElementById('member-move-out').value || null;

    let hasError = false;
    if (!name) {
      this.showError('member-name', 'Họ và tên không được để trống');
      hasError = true;
    }
    if (!moveIn) {
      this.showError('member-move-in', 'Ngày vào ở không được để trống');
      hasError = true;
    }
    if (moveOut && moveOut < moveIn) {
      this.showError('member-move-out', 'Ngày rời phòng không được trước ngày vào ở');
      hasError = true;
    }

    if (hasError) return;

    const payload = {
      full_name: name,
      phone: phone || null,
      move_in_date: moveIn,
      move_out_date: moveOut
    };

    try {
      if (this.editingMemberId) {
        await App.api(`/api/members/${this.editingMemberId}`, {
          method: 'PUT',
          body: JSON.stringify(payload)
        });
        App.toast('Cập nhật thông tin thành viên thành công!', 'success');
      } else {
        await App.api('/api/members', {
          method: 'POST',
          body: JSON.stringify(payload)
        });
        App.toast('Thêm thành viên mới thành công!', 'success');
      }

      bootstrap.Modal.getInstance(document.getElementById('memberModal')).hide();
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  openMoveOutModal(memberId, name) {
    this.editingMemberId = memberId;
    document.getElementById('moveout-member-name').textContent = name;
    document.getElementById('moveout-date').value = new Date().toISOString().slice(0, 10);
    const modal = new bootstrap.Modal(document.getElementById('moveOutModal'));
    modal.show();
  },

  async confirmMoveOut() {
    const dateVal = document.getElementById('moveout-date').value;
    if (!dateVal) {
      App.toast('Vui lòng chọn ngày rời phòng', 'warning');
      return;
    }
    try {
      await App.api(`/api/members/${this.editingMemberId}/move-out`, {
        method: 'POST',
        body: JSON.stringify({ move_out_date: dateVal })
      });
      App.toast('Đã ghi nhận ngày rời phòng thành công!', 'success');
      bootstrap.Modal.getInstance(document.getElementById('moveOutModal')).hide();
      this.loadData();
    } catch (err) {
      App.toast(err.message, 'danger');
    }
  },

  async confirmDelete(memberId, name) {
    if (!confirm(`Bạn có chắc chắn muốn xóa thành viên "${name}" (#${memberId})? Thao tác này không thể hoàn tác!`)) {
      return;
    }
    try {
      await App.api(`/api/members/${memberId}`, { method: 'DELETE' });
      App.toast('Đã xóa thành viên thành công!', 'success');
      this.loadData();
    } catch (err) {
      App.toast(`Không thể xóa: ${err.message}`, 'danger');
    }
  }
};
