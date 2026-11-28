<script>
  export let rows = 0;
  export let loading = false;
  export let error = '';
  export let emptyMessage = 'Aun no hay registros';
  export let onRetry = null;
</script>

<section class="panel">
  {#if error}
    <div class="state">
      <div class="icon">!</div>
      <strong>No se pudo cargar la informacion</strong>
      <p class="muted">{error}</p>
      {#if onRetry}<button class="secondary" on:click={onRetry}>Reintentar</button>{/if}
    </div>
  {:else if loading}
    <div class="skeleton" aria-busy="true" aria-live="polite">
      {#each Array(5) as _}<div class="skeleton-row"></div>{/each}
    </div>
  {:else if rows === 0}
    <div class="state">
      <div class="icon">◇</div>
      <strong>{emptyMessage}</strong>
      <p class="muted">Cuando haya datos, apareceran aqui.</p>
      <slot name="empty-action" />
    </div>
  {:else}
    <div class="table-wrap"><slot /></div>
  {/if}
</section>

<style>
  .state { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 38px 12px; gap: 6px; }
  .state p { margin-bottom: 8px; }
  .icon { width: 38px; height: 38px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); display: grid; place-items: center; font-weight: 700; margin-bottom: 6px; }
  .skeleton { display: grid; gap: 10px; padding: 10px 0; }
  .skeleton-row { height: 34px; border-radius: 6px; background: linear-gradient(90deg, var(--surface-2), var(--surface-3), var(--surface-2)); background-size: 200% 100%; animation: shimmer 1.4s linear infinite; }
  @keyframes shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
  @media (prefers-reduced-motion: reduce) { .skeleton-row { animation: none; } }
</style>
