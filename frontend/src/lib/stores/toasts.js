// Notificaciones y confirmaciones del panel.
import { writable } from 'svelte/store';

export const toasts = writable([]);
export const confirmState = writable(null);

let seq = 0;

export function notify(message, type = 'success') {
  const id = ++seq;
  toasts.update((list) => [...list, { id, message, type }]);
  setTimeout(() => dismiss(id), 4200);
  return id;
}

export function dismiss(id) {
  toasts.update((list) => list.filter((t) => t.id !== id));
}

/** Modal de confirmacion basico, sin alert() nativo. */
export function askConfirm(message) {
  return new Promise((resolve) => {
    confirmState.set({ message, resolve });
  });
}

export function resolveConfirm(value) {
  let current = null;
  const unsubscribe = confirmState.subscribe((v) => { current = v; });
  unsubscribe();
  confirmState.set(null);
  if (current && current.resolve) current.resolve(value);
}
