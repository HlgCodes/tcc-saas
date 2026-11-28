<script>
  import { apiJson, scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify, askConfirm } from '../lib/stores/toasts';

  let plans = [];
  let modules = [];
  let form = { name: '', price: 0, interval: 'monthly', yearly_discount: 0, max_businesses: 1, max_products: null, module_ids: [] };
  let saving = false;
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    const id = $activeServiceId;
    try {
      const [p, m] = await Promise.all([
        scopedJson('/api/plans', id),
        scopedJson('/api/modules', id),
      ]);
      if (seq !== loadSeq) return;
      plans = p; modules = m;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();

  async function createPlan() {
    if ($activeServiceId == null) { notify('Selecciona un servicio primero', 'error'); return; }
    saving = true;
    try {
      await scopedJson('/api/plans', $activeServiceId, {
        method: 'POST',
        body: JSON.stringify({ ...form, service_id: $activeServiceId }),
      });
      form = { name: '', price: 0, interval: 'monthly', yearly_discount: 0, max_businesses: 1, max_products: null, module_ids: [] };
      notify('Plan creado en ' + ($activeService ? $activeService.name : 'el servicio'));
      await load();
    } catch (e) { notify(e.message, 'error'); }
    finally { saving = false; }
  }

  function toggleModule(id) {
    form.module_ids = form.module_ids.includes(id)
      ? form.module_ids.filter((x) => x !== id)
      : [...form.module_ids, id];
  }

  async function togglePlan(p) {
    const verb = p.is_active ? 'desactivar' : 'activar';
    if (!(await askConfirm(`¿Deseas ${verb} el plan "${p.name}"?`))) return;
    try {
      await apiJson(`/api/plans/${p.id}${p.is_active ? '' : '/activate'}`, { method: p.is_active ? 'DELETE' : 'PUT' });
      notify(`Plan ${verb}do`);
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Planes"
  subtitle="Solo se muestran los planes del servicio activo."
/>

<TableCard rows={plans.length} {loading} {error} emptyMessage="Este servicio no tiene planes todavia" onRetry={load}>
  <table>
    <thead><tr><th>Plan</th><th class="num">Precio mensual</th><th class="num">Desc. anual</th><th class="num">Negocios</th><th>Modulos</th><th>Estado</th><th class="actions">Acciones</th></tr></thead>
    <tbody>
      {#each plans as p}
        <tr>
          <td><strong>{p.name}</strong></td>
          <td class="num">{money(p.price)}</td>
          <td class="num">{p.yearly_discount}%</td>
          <td class="num">{p.max_businesses}</td>
          <td class="muted">{p.modules.map((m) => m.code).join(', ') || '—'}</td>
          <td><StatusPill status={p.is_active} /></td>
          <td class="actions"><button class="secondary small" on:click={() => togglePlan(p)}>{p.is_active ? 'Desactivar' : 'Activar'}</button></td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Nuevo plan</h2><p class="muted">Se asocia automaticamente a {$activeService ? $activeService.name : 'ningun servicio'}.</p></div></div>
  <div class="grid-2">
    <Field label="Nombre"><input placeholder="Starter" bind:value={form.name} /></Field>
    <Field label="Precio mensual (COP)"><input type="number" bind:value={form.price} /></Field>
    <Field label="Intervalo">
      <select bind:value={form.interval}><option value="monthly">Mensual</option><option value="yearly">Anual</option></select>
    </Field>
    <Field label="Descuento anual (%)"><input type="number" bind:value={form.yearly_discount} /></Field>
    <Field label="Maximo de negocios"><input type="number" bind:value={form.max_businesses} /></Field>
    <Field label="Maximo de productos" hint="Vacio = ilimitado"><input type="number" bind:value={form.max_products} /></Field>
  </div>
  <div style="margin: 6px 0 14px;">
    <span class="field-label">Modulos del servicio</span>
    <div>
      {#each modules as m}
        <label class="checkbox"><input type="checkbox" checked={form.module_ids.includes(m.id)} on:change={() => toggleModule(m.id)} /> {m.code} <span class="muted">· {money(m.addon_price)}</span></label>
      {/each}
      {#if modules.length === 0}<p class="muted">Crea modulos para este servicio antes de armar el plan.</p>{/if}
    </div>
  </div>
  <button on:click={createPlan} disabled={saving || !form.name}>{saving ? 'Creando...' : 'Crear plan'}</button>
</section>

<style>
  .field-label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 8px; }
</style>
