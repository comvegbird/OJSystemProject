const API_BASE = '/api';

async function api(path, options = {}) {
  const {json, auth = true, ...request} = options;
  const token = auth ? sessionStorage.getItem('oj_token') : null;
  const headers = new Headers(request.headers);
  if (json !== undefined) {
    headers.set('Content-Type', 'application/json');
    request.body = JSON.stringify(json);
  }
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(`${API_BASE}${path}`, {...request, headers});
  const body = await response.json().catch(() => ({}));
  if (!response.ok || (body.code !== undefined && body.code !== 0)) {
    const error = new Error(body.message || `请求失败（HTTP ${response.status}）`);
    error.status = response.status;
    const retryAfter = response.headers.get('Retry-After');
    if (retryAfter && /^\d+$/.test(retryAfter)) error.retryAfter = Number(retryAfter);
    if (response.status === 401 && token && token === sessionStorage.getItem('oj_token')) {
      clearSession();
      window.dispatchEvent(new Event('oj:session-expired'));
    }
    throw error;
  }
  return body.data;
}

function clearSession() {
  sessionStorage.removeItem('oj_token');
  sessionStorage.removeItem('oj_user');
}
