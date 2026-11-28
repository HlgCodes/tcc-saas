<script>
  import { onMount } from 'svelte';
  import { services, activeServiceId, activeService, loadServices, setActiveService } from '../../stores/serviceContext';
  import { notify } from '../../stores/toasts';

  let loading = true;

  async function init() {
    try {
      await loadServices();
    } catch (e) {
      notify(e.message, 'error');
    } finally {
      loading = false;
    }
  }

  function change(event) {
    const value = event.target.value;
    setActiveService(value ? Number(value) : null);
  }

  onMount(init);
</script>

<div class="switcher" title="Cambia de servicio para ver sus planes y recursos aislados">
  <span class="caption">Servicio activo</span>
  <div class="control">
    <span class="dot"></span>
    <select value={$activeServiceId ?? ''} on:change={change} disabled={loading} aria-label="Servicio activo">
      <option value="">Todos los servicios</option>
      {#each $services as s}
        <option value={s.id}>{s.name}{s.is_active ? '' : ' (inactivo)'}</option>
      {/each}
    </select>
  </div>
  {#if $activeService}<span class="slug">{$activeService.slug}</span>{/if}
</div>

<style>
  .switcher { display: flex; align-items: center; gap: 10px; padding-right: 16px; border-right: 1px solid var(--line); }
  .caption { color: var(--muted); font-size: 11px; font-weight: 600; white-space: nowrap; }
  .control { display: flex; align-items: center; gap: 8px; background: var(--surface-2); border: 1px solid var(--line); border-radius: 8px; padding: 4px 10px; }
  .control .dot { color: var(--accent); width: 8px; height: 8px; }
  select { border: 0; background: transparent; box-shadow: none; padding: 4px 2px; font-weight: 650; width: auto; max-width: 190px; }
  select:focus { box-shadow: none; }
  .slug { color: var(--muted); font-size: 11px; font-family: ui-monospace, monospace; }
  @media (max-width: 1200px) { .slug { display: none; } }
  @media (max-width: 720px) { .caption { display: none; } .switcher { padding-right: 0; border: 0; } }
</style>
