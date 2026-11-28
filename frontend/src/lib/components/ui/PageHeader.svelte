<script>
  export let title = '';
  export let subtitle = '';
  export let eyebrow = '';
</script>

<header class="page-header">
  <div>
    {#if eyebrow}<div class="eyebrow">{eyebrow}</div>{/if}
    <h1>{title}</h1>
    {#if subtitle}<p class="muted">{subtitle}</p>{/if}
  </div>
  {#if $$slots.actions}<div class="actions"><slot name="actions" /></div>{/if}
</header>

<style>
  .page-header { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; margin-bottom: 22px; flex-wrap: wrap; }
  .eyebrow { color: var(--accent); font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-bottom: 6px; }
  h1 { margin: 0 0 4px; }
  p { margin: 0; }
  .actions { display: flex; gap: 8px; align-items: center; }
</style>
