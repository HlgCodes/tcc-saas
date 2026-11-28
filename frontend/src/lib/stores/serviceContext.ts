// Servicio activo del panel de administracion (nunca se muestra al publico).
import { writable, derived } from 'svelte/store';
import { apiJson } from '../api';

const KEY = 'tcc_active_service_id';

function read(): number | null {
  const raw = localStorage.getItem(KEY);
  const value = raw ? Number(raw) : NaN;
  return Number.isFinite(value) && value > 0 ? value : null;
}

export const services = writable<any[]>([]);
export const activeServiceId = writable<number | null>(read());

export const activeService = derived(
  [services, activeServiceId],
  ([$services, $id]) => $services.find((s) => s.id === $id) || null,
);

activeServiceId.subscribe((id) => {
  if (id == null) localStorage.removeItem(KEY);
  else localStorage.setItem(KEY, String(id));
});

export function setActiveService(id: number | null): void {
  activeServiceId.set(id);
}

/** Carga los servicios (incluye inactivos para el admin) y fija un contexto valido. */
export async function loadServices(): Promise<any[]> {
  const list = await apiJson<any[]>('/api/services?active_only=false');
  services.set(list);
  const current = list.find((s) => s.id === activeServiceIdValue());
  if (!current && list.length) setActiveService(list[0].id);
  return list;
}

function activeServiceIdValue(): number | null {
  let value: number | null = null;
  const unsubscribe = activeServiceId.subscribe((v) => { value = v; });
  unsubscribe();
  return value;
}
