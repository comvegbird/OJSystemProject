const API_BASE = '/api';

async function api(path, options = {}) {
  const token = localStorage.getItem('oj_token');
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const body = await response.json().catch(() => ({}));
  if (!response.ok || (body.code !== undefined && body.code !== 0)) {
    const error = new Error(body.message || `HTTP ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return body.data;
}

function requireLogin() {
  if (!localStorage.getItem('oj_token')) location.href = '/ui/';
}

function logout() {
  localStorage.removeItem('oj_token');
  localStorage.removeItem('oj_user');
  location.href = '/ui/';
}
