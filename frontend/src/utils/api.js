import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for adding auth tokens (future use)
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for handling errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// Dashboard API
export const dashboardAPI = {
  getSummary: () => api.get('/dashboard/summary'),
};

// Employees API
export const employeesAPI = {
  getAll: () => api.get('/employees'),
  getById: (id) => api.get(`/employees/${id}`),
};

// Admin Actions API
export const adminAPI = {
  terminateSession: (employeeId, adminId = 'admin') => 
    api.post('/admin/terminate-session', { employee_id: employeeId, admin_id: adminId }),
  restrictAccess: (employeeId, adminId = 'admin') => 
    api.post('/admin/restrict-access', { employee_id: employeeId, admin_id: adminId }),
  restoreAccess: (employeeId, adminId = 'admin') => 
    api.post('/admin/restore-access', { employee_id: employeeId, admin_id: adminId }),
};

// Audit Logs API
export const auditAPI = {
  getLogs: (limit = 50) => api.get(`/audit-logs?limit=${limit}`),
};

// Notifications API
export const notificationsAPI = {
  getAll: (unreadOnly = false) => api.get(`/notifications?unread_only=${unreadOnly}`),
  markAsRead: (id) => api.post(`/notifications/${id}/mark-read`),
};

// Risk Analysis API
export const riskAPI = {
  getAnalysis: () => api.get('/risk-analysis'),
};

// Reports API
export const reportsAPI = {
  generate: () => api.post('/reports/generate', {}, { responseType: 'blob' }),
  getSummary: () => api.get('/reports/summary'),
};

export default api;
