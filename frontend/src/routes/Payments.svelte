<script>
  import { apiJson, scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';
  import Field from '../lib/components/ui/Field.svelte';
  import { notify } from '../lib/stores/toasts';

  let payments = [];
  let subs = [];
  let form = { subscription_id: null, amount: 0, method: 'transfer', status: 'paid', reference: '' };
  let loading = true;
  let error = '';
  let paying = false;
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    try {
      const [p, s] = await Promise.all([
        scopedJson('/api/payments', $activeServiceId),
        scopedJson('/api/subscriptions', $activeServiceId),
      ]);
      if (seq !== loadSeq) return;
      payments = p; subs = s;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();

  async function register() {
    try {
      await apiJson('/api/payments', { method: 'POST', body: JSON.stringify(form) });
      form = { subscription_id: null, amount: 0, method: 'transfer', status: 'paid', reference: '' };
      notify('Pago registrado');
      await load();
    } catch (e) { notify(e.message, 'error'); }
  }

  async function pagarWompi() {
    if (!form.subscription_id || !form.amount) { notify('Selecciona una suscripcion y un monto', 'error'); return; }
    paying = true;
    try {
      const reference = `sub-${form.subscription_id}-${Date.now()}`;
      const data = await apiJson('/api/wompi/signature', { method: 'POST', body: JSON.stringify({ reference, amount: form.amount }) });
      await apiJson('/api/payments', {
        method: 'POST',
        body: JSON.stringify({ subscription_id: form.subscription_id, amount: form.amount, method: 'wompi', status: 'pending', reference }),
      });
      window.location.href = data.checkout_url;
    } catch (e) { notify(e.message, 'error'); }
    finally { paying = false; }
  }
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Pagos"
  subtitle="Transacciones de las suscripciones de este servicio."
/>

<TableCard rows={payments.length} {loading} {error} emptyMessage="No hay pagos en este servicio" onRetry={load}>
  <table>
    <thead><tr><th>Suscripcion</th><th class="num">Monto</th><th>Metodo</th><th>Estado</th><th>Referencia</th><th>Fecha</th></tr></thead>
    <tbody>
      {#each payments as p}
        <tr>
          <td><strong>#{p.subscription_id}</strong></td>
          <td class="num">{money(p.amount)}</td>
          <td class="muted">{p.method}</td>
          <td><StatusPill status={p.status} /></td>
          <td><code>{p.reference || '—'}</code></td>
          <td class="muted">{p.paid_at}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>

<section class="panel">
  <div class="panel-header"><div><h2>Registrar pago</h2><p class="muted">El pago salda la factura y activa la suscripcion.</p></div></div>
  <div class="grid-2">
    <Field label="Suscripcion">
      <select bind:value={form.subscription_id}><option value={null}>Seleccionar suscripcion</option>{#each subs as s}<option value={s.id}>#{s.id} · {s.plan_name}</option>{/each}</select>
    </Field>
    <Field label="Monto (COP)"><input type="number" bind:value={form.amount} /></Field>
    <Field label="Metodo">
      <select bind:value={form.method}><option value="transfer">Transferencia</option><option value="card">Tarjeta</option><option value="cash">Efectivo</option><option value="other">Otro</option></select>
    </Field>
    <Field label="Estado">
      <select bind:value={form.status}><option value="paid">Pagado</option><option value="pending">Pendiente</option><option value="failed">Fallido</option></select>
    </Field>
    <Field label="Referencia"><input bind:value={form.reference} /></Field>
  </div>
  <div class="row">
    <button on:click={register} disabled={!form.subscription_id || !form.amount}>Registrar pago</button>
    <button class="secondary" on:click={pagarWompi} disabled={paying || !form.subscription_id || !form.amount}>{paying ? 'Redirigiendo...' : 'Pagar con Wompi'}</button>
  </div>
</section>
