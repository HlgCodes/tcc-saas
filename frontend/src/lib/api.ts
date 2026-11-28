// Cliente API con sesion reactiva y soporte de servicio activo (solo admin).
import { writable, get } from 'svelte/store';

const TOKEN_KEY = 'tcc_admin_token';

export const token = writable<string | null>(localStorage.getItem(TOKEN_KEY));
token.subscribe((value) => {
  if (value) localStorage.setItem(TOKEN_KEY, value);
  else localStorage.removeItem(TOKEN_KEY);
});

export function getToken(): string | null {
  return get(token);
}

export function setToken(value: string): void {
  token.set(value);
}

export function clearToken(): void {
  token.set(null);
}

export function goTo(path: string): void {
  location.hash = path.startsWith('#') ? path : `#${path}`;
}

export async function apiFetch(path: string, opts: RequestInit = {}): Promise<Response> {
  const current = getToken();
  const headers: Record<string, string> = { ...(opts.headers as Record<string, string> || {}) };
  if (current) headers['Authorization'] = `Bearer ${current}`;
  if (opts.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';

  const res = await fetch(path, { ...opts, headers });
  if (res.status === 401 && current && !path.startsWith('/api/auth/login')) {
    clearToken();
    goTo('/admin/login');
  }
  return res;
}

/** Llama a la API y lanza un Error con el mensaje del backend si falla. */
export async function apiJson<T = any>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await apiFetch(path, opts);
  if (!res.ok) {
    let message = `Error ${res.status}`;
    try {
      const body = await res.json();
      message = body.detail || body.message || message;
    } catch (_) {
      // respuesta sin cuerpo JSON
    }
    throw new Error(message);
  }
  return res.status === 204 ? (null as T) : await res.json();
}

/** Version de apiJson que agrega el servicio activo a la query. */
export async function scopedJson<T = any>(
  path: string,
  serviceId: number | null,
  opts: RequestInit = {},
): Promise<T> {
  const url = new URL(path, location.origin);
  if (serviceId != null && !url.searchParams.has('service_id')) {
    url.searchParams.set('service_id', String(serviceId));
  }
  return apiJson<T>(url.pathname + url.search, opts);
}

export function money(value: number): string {
  return new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 }).format(value || 0);
}
