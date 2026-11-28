<script>
  import { apiJson, scopedJson } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify } from '../lib/stores/toasts';

  let customers = [];
  let form = { name: '', contact_name: '', email: '' };
  let saving = false;
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    try {
      const data = await scopedJson('/api/customers', $activeServiceId);
      if (seq === loadSeq) customers = data;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();

  async function create() {
    saving = true;
    try {
      await apiJson('/api/customers', { method: 'POST', body: JSON.stringify(form) });
      form = { name: '', contact_name: '', email: '' };
      notify('Cliente registrado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
    finally { saving = false; }
  }
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Clientes"
  subtitle="Clientes con suscripcion en el servicio activo."
/>

<TableCard rows={customers.length} {loading} {error} emptyMessage="No hay clientes en este servicio" onRetry={load}>
  <table>
    <thead><tr><th>Cliente</th><th>Contacto</th><th>Email</th><th>Estado</th></tr></thead>
    <tbody>
      {#each customers as c}
        <tr><td><strong>{c.name}</strong></td><td>{c.contact_name}</td><td>{c.email}</td><td><StatusPill status={c.is_active} /></td></tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Registrar cliente</h2><p class="muted">El cliente se asocia al servicio al crear su suscripcion.</p></div></div>
  <div class="grid-2">
    <Field label="Nombre del cliente"><input bind:value={form.name} /></Field>
    <Field label="Persona de contacto"><input bind:value={form.contact_name} /></Field>
    <Field label="Email"><input type="email" bind:value={form.email} /></Field>
  </div>
  <button on:click={create} disabled={saving || !form.name || !form.email}>{saving ? 'Registrando...' : 'Registrar cliente'}</button>
</section>
