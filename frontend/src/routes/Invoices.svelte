<script>
  import { scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import StatusPill from '../lib/components/ui/StatusPill.svelte';

  let invoices = [];
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    try {
      const data = await scopedJson('/api/invoices', $activeServiceId);
      if (seq === loadSeq) invoices = data;
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, load();
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Facturas"
  subtitle="Facturas generadas por las suscripciones del servicio activo."
/>

<TableCard rows={invoices.length} {loading} {error} emptyMessage="No hay facturas en este servicio" onRetry={load}>
  <table>
    <thead><tr><th>Factura</th><th>Suscripcion</th><th class="num">Monto</th><th>Estado</th><th>Emision</th><th>Pago</th></tr></thead>
    <tbody>
      {#each invoices as inv}
        <tr>
          <td><strong>#{inv.id}</strong></td>
          <td>#{inv.subscription_id}</td>
          <td class="num">{money(inv.amount)}</td>
          <td><StatusPill status={inv.status} /></td>
          <td class="muted">{inv.issued_at}</td>
          <td class="muted">{inv.paid_at || '—'}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</TableCard>
