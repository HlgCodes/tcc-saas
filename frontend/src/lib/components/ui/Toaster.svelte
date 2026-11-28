<script>
  import { toasts, dismiss } from '../../stores/toasts';
</script>

<div class="toaster" aria-live="polite">
  {#each $toasts as t (t.id)}
    <div class="toast {t.type}">
      <span class="mark">{t.type === 'error' ? '!' : '✓'}</span>
      <span>{t.message}</span>
      <button class="ghost small" aria-label="Cerrar" on:click={() => dismiss(t.id)}>×</button>
    </div>
  {/each}
</div>

<style>
  .toaster { position: fixed; right: 20px; bottom: 20px; z-index: 100; display: grid; gap: 8px; width: min(360px, calc(100vw - 40px)); }
  .toast { display: flex; align-items: center; gap: 10px; background: var(--ink); color: #fff; padding: 12px 14px; border-radius: var(--radius); box-shadow: var(--shadow); font-size: 13px; }
  .toast.error { background: var(--danger); }
  .toast .mark { width: 20px; height: 20px; border-radius: 50%; background: rgba(255,255,255,.18); display: grid; place-items: center; font-weight: 700; flex: none; }
  .toast button { margin-left: auto; color: inherit; }
  .toast button:hover { background: rgba(255,255,255,.12); }
</style>
