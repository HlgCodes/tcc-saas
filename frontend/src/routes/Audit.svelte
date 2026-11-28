<script>
  import { apiJson } from '../lib/api';
  import { activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import Field from '../lib/components/ui/Field.svelte';

  let logs = [];
  let entity = '';
  let loading = true;
  let error = '';

  async function load() {
    loading = true; error = '';
    const params = new URLSearchParams({ limit: '100' });
    if (entity) params.set('entity', entity);
    try { logs = await apiJson(`/api/audit?${params}`); }
    catch (e) { error = e.message; }
    finally { loading = false; }
  }

  $: entity, load();
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Global'}
  title="Auditoria"
  subtitle="Registro de acciones realizadas en el panel."
>
  <button slot="actions" class="secondary small" on:click={load}>Actualizar</button>
</PageHeader>

<div class="panel filters">
  <Field label="Filtrar por entidad">
    <select bind:value={entity}>
      <option value="">Todas</option>
      <option value="service">Servicios</option>
      <option value="plan">Planes</option>
      <option value="subscription">Suscripciones</option>
      <option value="payment">Pagos</option>
      <option value="wompi">Wompi</option>
    </select>
  </Field>
</div>

<TableCard rows={logs.length} {loading} {error} emptyMessage="No hay acciones registradas" onRetry={load}>
  <table>
    <thead><tr><th>Fecha</th><th>Actor</th><th>Accion</th><th>Entidad</th><th>Detalle</th></tr></thead>
    <tbody>
      {#each logs as log}
        <tr>
          <td class="muted">{new Date(log.created_at).toLocaleString('es-CO')}</td>
          <td>{log.actor || 'sistema'}</td>
          <td><code>{log.action}</code></td>
          <td>{log.entity} {log.entity_id ? `#${log.entity_id}` : ''}</td>
          <td class="muted">{log.details || '—'}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<style>
  .filters { padding: 14px 18px; max-width: 320px; }
</style>
