/**
 * Shared API helper for WAYSAATHI with CSRF cookie handling and structured error extraction.
 */
window.WaysaathiAPI = (function () {
  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(';') : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const cookie = cookies[i].trim();
      if (cookie.startsWith(name + '=')) {
        return decodeURIComponent(cookie.substring(name.length + 1));
      }
    }
    return '';
  }

  async function request(url, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign({ Accept: 'application/json' }, options.headers || {});

    if (method !== 'GET' && method !== 'HEAD') {
      headers['Content-Type'] = headers['Content-Type'] || 'application/json';
      const csrf = getCookie('csrftoken');
      if (csrf) {
        headers['X-CSRFToken'] = csrf;
      }
    }

    const response = await fetch(url, {
      method,
      headers,
      credentials: 'same-origin',
      body: options.body ? JSON.stringify(options.body) : undefined,
    });

    let payload = null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      payload = await response.json();
    }

    if (!response.ok) {
      const message =
        (payload && (payload.detail || payload.non_field_errors?.[0])) ||
        `Request failed (${response.status})`;
      const err = new Error(message);
      err.status = response.status;
      err.code = payload && payload.code ? payload.code : null;
      err.payload = payload;
      throw err;
    }

    return payload;
  }

  return { request, getCookie };
})();
