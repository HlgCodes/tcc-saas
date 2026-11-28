<script>
  import { routeInfo } from '../../config/navigation';
  export let route = '/admin';
  $: info = routeInfo(route);
</script>

<nav class="crumbs" aria-label="Ruta de navegacion">
  <span>Panel</span>
  {#if info}
    <span class="sep">/</span>
    <span class="muted">{info.group}</span>
    <span class="sep">/</span>
    <strong>{info.label}</strong>
  {:else if route !== '/admin'}
    <span class="sep">/</span><strong>{route}</strong>
  {/if}
</nav>

<style>
  .crumbs { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); }
  .crumbs strong { color: var(--text); font-weight: 650; }
  .sep { color: var(--line-strong); }
</style>
