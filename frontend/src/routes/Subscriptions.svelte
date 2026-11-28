<script>
  import { apiJson, scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify, askConfirm } from '../lib/stores/toasts';

  let subs = [];
  let customers = [];
  let plans = [];
  let form = { customer_id: null, plan_id: null, auto_renew: true };
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    const id = $activeServiceId;
    try {
      const [s, c, p] = await Promise.all([
        scopedJson('/api/subscriptions', id),
        scopedJson('/api/customers', id),
        scopedJson('/api/plans?active_only=true', id),
      ]);
      if (seq !== loadSeq) return;
      subs = s; customers = c; plans = p;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();

  async function subscribe() {
    try {
      await apiJson('/api/subscriptions', { method: 'POST', body: JSON.stringify(form) });
      form = { customer_id: null, plan_id: null, auto_renew: true };
      notify('Suscripcion creada');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  async function changePlan(id, newPlanId) {
    if (!newPlanId) return;
    try {
      await apiJson(`/api/subscriptions/${id}/change-plan`, { method: 'PUT', body: JSON.stringify({ new_plan_id: Number(newPlanId) }) });
      notify('Plan actualizado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  async function cancel(id) {
    if (!(await askConfirm('¿Cancelar esta suscripcion?'))) return;
    try {
      await apiJson(`/api/subscriptions/${id}/cancel`, { method: 'PUT' });
      notify('Suscripcion cancelada');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  async function renew(id) {
    try {
      await apiJson(`/api/subscriptions/${id}/renew`, { method: 'PUT' });
      notify('Suscripcion renovada');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Suscripciones"
  subtitle="El cambio de plan solo permite planes de este servicio."
/>

<TableCard rows={subs.length} {loading} {error} emptyMessage="No hay suscripciones en este servicio" onRetry={load}>
  <table>
    <thead><tr><th>Cliente</th><th>Servicio</th><th>Plan</th><th>Estado</th><th class="num">Fin periodo</th><th class="num">Dias</th><th class="actions">Acciones</th></tr></thead>
    <tbody>
      {#each subs as s}
        <tr>
          <td><strong>#{s.customer_id}</strong></td>
          <td class="muted">{s.service_name || s.service_id || '—'}</td>
          <td>{s.plan_name || s.plan_id}</td>
          <td><StatusPill status={s.status} /></td>
          <td class="num">{s.period_end}</td>
          <td class="num">{s.days_remaining}</td>
          <td class="actions">
            <select aria-label="Cambiar plan" on:change={(e) => changePlan(s.id, e.target.value)}>
              <option value="">Cambiar plan</option>
              {#each plans as p}<option value={p.id}>{p.name}</option>{/each}
            </select>
            <button class="secondary small" on:click={() => renew(s.id)}>Renovar</button>
            <button class="small" on:click={() => cancel(s.id)}>Cancelar</button>
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Nueva suscripcion</h2><p class="muted">Se crea en prueba con su factura abierta.</p></div></div>
  <div class="grid-2">
    <Field label="Cliente">
      <select bind:value={form.customer_id}><option value={null}>Seleccionar cliente</option>{#each customers as c}<option value={c.id}>{c.name}</option>{/each}</select>
    </Field>
    <Field label="Plan del servicio">
      <select bind:value={form.plan_id}><option value={null}>Seleccionar plan</option>{#each plans as p}<option value={p.id}>{p.name} ({money(p.price)})</option>{/each}</select>
    </Field>
  </div>
  <label class="checkbox"><input type="checkbox" bind:checked={form.auto_renew} /> Auto-renovar</label>
  <div><button on:click={subscribe} disabled={!form.customer_id || !form.plan_id}>Suscribir</button></div>
</section>
