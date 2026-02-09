const API_BASE_URL = import.meta.env.REACT_APP_BACKEND_URL || '';

class ApiService {
  private token: string | null = null;

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('xau_token', token);
    } else {
      localStorage.removeItem('xau_token');
    }
  }

  getToken(): string | null {
    if (!this.token) {
      this.token = localStorage.getItem('xau_token');
    }
    return this.token;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${API_BASE_URL}/api${endpoint}`;
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    const token = this.getToken();
    if (token) {
      (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || 'Request failed');
    }

    return response.json();
  }

  // Auth endpoints
  async register(data: { email: string; name: string; password: string }) {
    return this.request<{
      message: string;
      access_token: string;
      user: any;
    }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async login(data: { email: string; password: string }) {
    return this.request<{
      access_token: string;
      subscription_active: boolean;
      subscription_message: string | null;
      user: any;
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getMe() {
    return this.request<any>('/auth/me');
  }

  // Terminal endpoints
  async connectTerminal(data: { account_id: string; server: string; password: string }) {
    return this.request<{
      message: string;
      terminal_id: string;
      bridge_token: string;
    }>('/terminals/connect', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getTerminals() {
    return this.request<any[]>('/terminals');
  }

  async getTerminal(terminalId: string) {
    return this.request<any>(`/terminals/${terminalId}`);
  }

  async getTerminalStatus(terminalId: string) {
    return this.request<any>(`/terminals/${terminalId}/status`);
  }

  async disconnectTerminal(terminalId: string) {
    return this.request<any>(`/terminals/${terminalId}`, { method: 'DELETE' });
  }

  async getBridgeToken(terminalId: string) {
    return this.request<any>(`/terminals/${terminalId}/bridge-token`);
  }

  // Trading endpoints
  async controlBot(terminalId: string, action: 'start' | 'stop') {
    return this.request<any>('/trading/bot/control', {
      method: 'POST',
      body: JSON.stringify({ terminal_id: terminalId, action }),
    });
  }

  async getBotStatus(terminalId: string) {
    return this.request<any>(`/trading/bot/status/${terminalId}`);
  }

  async getBotSettings(terminalId: string) {
    return this.request<any>(`/trading/bot/settings/${terminalId}`);
  }

  async updateBotSettings(terminalId: string, settings: any) {
    return this.request<any>(`/trading/bot/settings/${terminalId}`, {
      method: 'PUT',
      body: JSON.stringify(settings),
    });
  }

  async getOpenTrades(terminalId?: string) {
    const params = terminalId ? `?terminal_id=${terminalId}` : '';
    return this.request<any[]>(`/trading/trades/open${params}`);
  }

  async getTradeHistory(terminalId?: string, limit = 50) {
    const params = new URLSearchParams();
    if (terminalId) params.append('terminal_id', terminalId);
    params.append('limit', limit.toString());
    return this.request<any[]>(`/trading/trades/history?${params}`);
  }

  async getPerformance(terminalId: string) {
    return this.request<any>(`/trading/performance/${terminalId}`);
  }

  async getAIAnalysis(terminalId: string) {
    return this.request<any>(`/trading/analysis/${terminalId}`);
  }

  async getNews() {
    return this.request<any>('/trading/news');
  }

  async getSessionInfo() {
    return this.request<any>('/trading/session-info');
  }

  // Subscription endpoints
  async getSubscriptionTiers() {
    return this.request<any[]>('/subscriptions/tiers');
  }

  async getMySubscription() {
    return this.request<any>('/subscriptions/my-subscription');
  }

  async getPaymentMethods() {
    return this.request<any>('/subscriptions/payment-methods');
  }

  async upgradeSubscription(data: { tier: string; payment_method: string; transaction_hash: string }) {
    return this.request<any>('/subscriptions/upgrade', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getPaymentHistory() {
    return this.request<any[]>('/subscriptions/payment-history');
  }

  // Admin endpoints
  async adminGetUsers(skip = 0, limit = 100) {
    return this.request<any[]>(`/admin/users?skip=${skip}&limit=${limit}`);
  }

  async adminGetUser(userId: string) {
    return this.request<any>(`/admin/users/${userId}`);
  }

  async adminUpdateUser(userId: string, updates: any) {
    return this.request<any>(`/admin/users/${userId}`, {
      method: 'PUT',
      body: JSON.stringify(updates),
    });
  }

  async adminResetPassword(userId: string) {
    return this.request<any>(`/admin/users/${userId}/reset-password`, { method: 'POST' });
  }

  async adminGetPayments(status?: string) {
    const params = status ? `?status=${status}` : '';
    return this.request<any[]>(`/admin/payments${params}`);
  }

  async adminConfirmPayment(paymentId: string, status: string, notes?: string) {
    return this.request<any>('/admin/payments/confirm', {
      method: 'POST',
      body: JSON.stringify({ payment_id: paymentId, status, admin_notes: notes }),
    });
  }

  async adminGetPaymentSettings() {
    return this.request<any>('/admin/settings/payment');
  }

  async adminUpdatePaymentSettings(settings: any) {
    return this.request<any>('/admin/settings/payment', {
      method: 'PUT',
      body: JSON.stringify(settings),
    });
  }

  async adminGetStats() {
    return this.request<any>('/admin/stats/overview');
  }

  async adminGetActivityLogs(limit = 50) {
    return this.request<any[]>(`/admin/stats/activity-logs?limit=${limit}`);
  }
}

export const api = new ApiService();
export default api;
