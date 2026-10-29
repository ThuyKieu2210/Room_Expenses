/**
 * UI-08: Cài đặt phòng trọ (Settings)
 */

const SettingsModule = {
  async loadData() {
    try {
      const res = await App.api('/api/settings');
      const settings = res.data || {};

      document.getElementById('set-room-name').value = settings.room_name || '';
      document.getElementById('set-room-address').value = settings.room_address || '';
      document.getElementById('set-default-rent').value = settings.default_room_rent || '3000000';
      document.getElementById('set-elec-price').value = settings.default_electricity_price || '3500';
      document.getElementById('set-water-price').value = settings.default_water_price || '25000';
      document.getElementById('set-internet-fee').value = settings.default_internet_fee || '100000';
    } catch (err) {
      console.error("Error loading settings:", err);
      App.toast(`Lỗi khi tải cài đặt: ${err.message}`, 'danger');
    }
  },

  async saveSettings() {
    const payload = {
      room_name: document.getElementById('set-room-name').value.trim(),
      room_address: document.getElementById('set-room-address').value.trim(),
      default_room_rent: document.getElementById('set-default-rent').value.trim(),
      default_electricity_price: document.getElementById('set-elec-price').value.trim(),
      default_water_price: document.getElementById('set-water-price').value.trim(),
      default_internet_fee: document.getElementById('set-internet-fee').value.trim()
    };

    try {
      await App.api('/api/settings', {
        method: 'PUT',
        body: JSON.stringify(payload)
      });
      App.toast('Đã lưu cấu hình phòng trọ thành công!', 'success');

      // Update room title in sidebar if updated
      const brandEl = document.querySelector('.brand-title');
      if (brandEl && payload.room_name) {
        brandEl.textContent = payload.room_name;
      }
    } catch (err) {
      App.toast(`Lỗi khi lưu cài đặt: ${err.message}`, 'danger');
    }
  }
};
