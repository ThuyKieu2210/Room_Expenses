/**
 * Room Expenses - App Core & Shared Utilities
 */

const App = {
  currentMonth: new Date().toISOString().slice(0, 7), // YYYY-MM
  theme: localStorage.getItem('theme') || 'light',

  init() {
    this.applyTheme(this.theme);
    this.initMonthPicker();
    this.bindEvents();
    this.initRouter();
  },

  applyTheme(theme) {
    this.theme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
    const icon = document.getElementById('theme-icon');
    if (icon) {
      icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
    }
  },

  toggleTheme() {
    this.applyTheme(this.theme === 'dark' ? 'light' : 'dark');
  },

  initMonthPicker() {
    const picker = document.getElementById('global-month-picker');
    if (picker) {
      picker.value = this.currentMonth;
      picker.addEventListener('change', (e) => {
        this.currentMonth = e.target.value;
        this.onMonthChange();
      });
    }
  },

  onMonthChange() {
    // Notify all active modules of the month change
    if (typeof Dashboard !== 'undefined' && Dashboard.loadData) Dashboard.loadData();
    if (typeof Expenses !== 'undefined' && Expenses.loadData) Expenses.loadData();
    if (typeof Bills !== 'undefined' && Bills.loadData) Bills.loadData();
    if (typeof Payments !== 'undefined' && Payments.loadData) Payments.loadData();
  },

  bindEvents() {
    // Nav links
    document.querySelectorAll('.nav-link-custom').forEach(link => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const tab = link.getAttribute('data-tab');
        this.switchTab(tab);
      });
    });

    // Theme toggle
    const themeBtn = document.getElementById('theme-toggle-btn');
    if (themeBtn) {
      themeBtn.addEventListener('click', () => this.toggleTheme());
    }

    // Mobile sidebar toggle
    const mobileToggle = document.getElementById('mobile-sidebar-toggle');
    if (mobileToggle) {
      mobileToggle.addEventListener('click', () => {
        document.querySelector('.sidebar').classList.toggle('mobile-open');
      });
    }
  },

  initRouter() {
    // Load hash or default to dashboard
    const hash = window.location.hash.replace('#', '') || 'dashboard';
    this.switchTab(hash);
  },

  switchTab(tabName) {
    // Update active nav link
    document.querySelectorAll('.nav-link-custom').forEach(link => {
      link.classList.toggle('active', link.getAttribute('data-tab') === tabName);
    });

    // Update active tab pane
    document.querySelectorAll('.tab-pane-view').forEach(pane => {
      pane.classList.remove('active');
    });

    const activePane = document.getElementById(`tab-${tabName}`);
    if (activePane) {
      activePane.classList.add('active');
      window.location.hash = tabName;
    }

    // Close mobile sidebar if open
    const sidebar = document.querySelector('.sidebar');
    if (sidebar) sidebar.classList.remove('mobile-open');

    // Trigger tab-specific load functions
    switch (tabName) {
      case 'dashboard':
        if (typeof Dashboard !== 'undefined') Dashboard.loadData();
        break;
      case 'members':
        if (typeof Members !== 'undefined') Members.loadData();
        break;
      case 'expenses':
        if (typeof Expenses !== 'undefined') Expenses.loadData();
        break;
      case 'bills':
        if (typeof Bills !== 'undefined') Bills.loadData();
        break;
      case 'payments':
        if (typeof Payments !== 'undefined') Payments.loadData();
        break;
      case 'statistics':
        if (typeof Statistics !== 'undefined') Statistics.loadData();
        break;
      case 'history':
        if (typeof HistoryModule !== 'undefined') HistoryModule.loadData();
        break;
      case 'settings':
        if (typeof SettingsModule !== 'undefined') SettingsModule.loadData();
        break;
    }
  },

  // API Request Wrapper
  async api(endpoint, options = {}) {
    try {
      const defaultHeaders = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      };

      const response = await fetch(endpoint, {
        cache: 'no-store',
        ...options,
        headers: { ...defaultHeaders, ...options.headers }
      });

      const json = await response.json();
      if (!response.ok || json.success === false) {
        throw new Error(json.message || `Lỗi HTTP ${response.status}`);
      }
      return json;
    } catch (err) {
      console.error(`API Error on ${endpoint}:`, err);
      throw err;
    }
  },

  // Formatting helpers
  formatCurrency(amount) {
    if (amount === null || amount === undefined || isNaN(amount)) return '0 đ';
    const num = Math.round(Number(amount));
    return num.toLocaleString('vi-VN') + ' đ';
  },

  formatDate(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    const day = String(d.getDate()).padStart(2, '0');
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const year = d.getFullYear();
    return `${day}/${month}/${year}`;
  },

  formatDateTime(dtStr) {
    if (!dtStr) return '—';
    const d = new Date(dtStr);
    if (isNaN(d.getTime())) return dtStr;
    const day = String(d.getDate()).padStart(2, '0');
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const year = d.getFullYear();
    const hours = String(d.getHours()).padStart(2, '0');
    const mins = String(d.getMinutes()).padStart(2, '0');
    return `${day}/${month}/${year} ${hours}:${mins}`;
  },

  formatMonth(monthStr) {
    if (!monthStr) return '—';
    const parts = monthStr.split('-');
    if (parts.length >= 2) {
      return `${parts[1]}/${parts[0]}`;
    }
    return monthStr;
  },

  // Toast notifications
  toast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container-custom';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast-item ${type}`;

    let icon = 'bi-info-circle-fill';
    if (type === 'success') icon = 'bi-check-circle-fill';
    if (type === 'danger') icon = 'bi-exclamation-triangle-fill';
    if (type === 'warning') icon = 'bi-exclamation-circle-fill';

    toast.innerHTML = `
      <i class="bi ${icon}" style="font-size: 18px;"></i>
      <div style="flex: 1; font-size: 13.5px; font-weight: 500;">${message}</div>
    `;

    container.appendChild(toast);

    setTimeout(() => {
      toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  }
};

window.addEventListener('DOMContentLoaded', () => {
  App.init();
});
