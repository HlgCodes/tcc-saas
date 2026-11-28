<script>
  import { apiJson } from '../lib/api';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify, askConfirm } from '../lib/stores/toasts';

  let services = [];
  let form = { name: '', slug: '', description: '' };
  let editing = null;
  let saving = false;
  let loading = true;
  let error = '';

  async function load() {
    loading = true; error = '';
    try { services = await apiJson('/api/services?active_only=false'); }
    catch (e) { error = e.message; }
    finally { loading = false; }
  }

  async function create() {
    saving = true;
    try {
      await apiJson('/api/services', { method: 'POST', body: JSON.stringify(form) });
      form = { name: '', slug: '', description: '' };
      notify('Servicio creado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
    finally { saving = false; }
  }

  async function saveEdit(s) {
    try {
      await apiJson(`/api/services/${s.id}`, {
        method: 'PUT',
        body: JSON.stringify({ name: s.name, slug: s.slug, description: s.description, is_active: s.is_active }),
      });
      editing = null;
      notify('Servicio actualizado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  async function toggle(s) {
    const action = s.is_active ? 'desactivar' : 'activar';
    if (!(await askConfirm(`¿Deseas ${action} "${s.name}"? Sus planes y modulos seguiran intactos.`))) return;
    try {
      await apiJson(`/api/services/${s.id}`, {
        method: 'PUT', body: JSON.stringify({ is_active: !s.is_active }),
      });
      notify(`Servicio ${action}do`);
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  load();
</script>

<PageHeader title="Servicios" subtitle="Cada servicio tiene sus propios planes, modulos, clientes y reportes." />

<TableCard rows={services.length} {loading} {error} emptyMessage="Aun no hay servicios" onRetry={load}>
  <table>
    <thead><tr><th>Servicio</th><th>Slug</th><th>Descripcion</th><th>Estado</th><th class="actions">Acciones</th></tr></thead>
    <tbody>
      {#each services as s}
        <tr>
          {#if editing === s.id}
            <td><input bind:value={s.name} /></td>
            <td><input bind:value={s.slug} /></td>
            <td><input bind:value={s.description} /></td>
            <td><StatusPill status={s.is_active} /></td>
            <td class="actions"><button class="small" on:click={() => saveEdit(s)}>Guardar</button><button class="secondary small" on:click={() => (editing = null)}>Cancelar</button></td>
          {:else}
            <td><strong>{s.name}</strong></td>
            <td><code>{s.slug}</code></td>
            <td class="muted">{s.description || '—'}</td>
            <td><StatusPill status={s.is_active} /></td>
            <td class="actions">
              <button class="secondary small" on:click={() => (editing = s.id)}>Editar</button>
              <button class="small" on:click={() => toggle(s)}>{s.is_active ? 'Desactivar' : 'Activar'}</button>
            </td>
          {/if}
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Nuevo servicio</h2><p class="muted">Se crea vacio; luego agrega modulos y planes desde el selector de servicio.</p></div></div>
  <div class="grid-2">
    <Field label="Nombre"><input placeholder="Ej. MenuQR" bind:value={form.name} /></Field>
    <Field label="Slug"><input placeholder="menuqr" bind:value={form.slug} /></Field>
    <div style="grid-column: 1 / -1;">
      <Field label="Descripcion"><input placeholder="Descripcion corta" bind:value={form.description} /></Field>
    </div>
  </div>
  <button on:click={create} disabled={saving || !form.name || !form.slug}>{saving ? 'Creando...' : 'Crear servicio'}</button>
</section>
