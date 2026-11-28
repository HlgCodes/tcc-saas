<script>
  import { scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify } from '../lib/stores/toasts';

  let modules = [];
  let form = { code: '', name: '', description: '', addon_price: 0 };
  let saving = false;
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    try {
      const data = await scopedJson('/api/modules', $activeServiceId);
      if (seq === loadSeq) modules = data;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();

  async function create() {
    if ($activeServiceId == null) { notify('Selecciona un servicio primero', 'error'); return; }
    saving = true;
    try {
      await scopedJson('/api/modules', $activeServiceId, {
        method: 'POST', body: JSON.stringify({ ...form, service_id: $activeServiceId }),
      });
      form = { code: '', name: '', description: '', addon_price: 0 };
      notify('Modulo creado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
    finally { saving = false; }
  }
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Modulos"
  subtitle="Funcionalidades exclusivas de este servicio, disponibles al armar sus planes."
/>

<TableCard rows={modules.length} {loading} {error} emptyMessage="Este servicio no tiene modulos" onRetry={load}>
  <table>
    <thead><tr><th>Codigo</th><th>Nombre</th><th>Descripcion</th><th class="num">Adicional</th><th>Estado</th></tr></thead>
    <tbody>
      {#each modules as m}
        <tr>
          <td><code>{m.code}</code></td>
          <td><strong>{m.name}</strong></td>
          <td class="muted">{m.description || '—'}</td>
          <td class="num">{money(m.addon_price)}</td>
          <td><StatusPill status={m.is_active} /></td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Nuevo modulo</h2><p class="muted">Pertenece a {$activeService ? $activeService.name : 'ningun servicio'} y no es visible en otros.</p></div></div>
  <div class="grid-2">
    <Field label="Codigo"><input placeholder="core" bind:value={form.code} /></Field>
    <Field label="Nombre"><input placeholder="Core" bind:value={form.name} /></Field>
    <div style="grid-column: 1 / -1;">
      <Field label="Descripcion"><input bind:value={form.description} /></Field>
    </div>
    <Field label="Precio adicional (COP)"><input type="number" bind:value={form.addon_price} /></Field>
  </div>
  <button on:click={create} disabled={saving || !form.code || !form.name}>{saving ? 'Creando...' : 'Crear modulo'}</button>
</section>
