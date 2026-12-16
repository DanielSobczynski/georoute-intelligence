// Same-origin HTTP client. Coordinates in API contracts are [longitude, latitude].
export const API_BASE = '/api/v1';

export class ApiError extends Error {
  constructor(message, status = null, code = null, details = []) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export async function request(path, {method = 'GET', body, timeoutMs = 30000} = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {Accept: 'application/json', ...(body === undefined ? {} : {'Content-Type': 'application/json'})},
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
      cache: 'no-store',
    });
    let data;
    try { data = await response.json(); }
    catch (error) {
      if (controller.signal.aborted) throw error;
      throw new ApiError(`Invalid JSON response (HTTP ${response.status})`, response.status);
    }
    if (!response.ok) {
      throw new ApiError(data?.message || `Request failed (HTTP ${response.status})`, response.status, data?.code, data?.details);
    }
    return data;
  } catch (error) {
    if (controller.signal.aborted) throw new ApiError('Request timed out. Check the server and try again.');
    if (error instanceof ApiError) throw error;
    throw new ApiError('Cannot reach the API. Check the server and try again.');
  } finally { clearTimeout(timeout); }
}
export const getHealth = () => request('/health');
export const getDataset = () => request('/datasets');
export const runAssessment = payload => request('/assessments', {method: 'POST', body: payload, timeoutMs: 60000});

export const runRoute = payload => request('/routes', {method:'POST', body:payload});
