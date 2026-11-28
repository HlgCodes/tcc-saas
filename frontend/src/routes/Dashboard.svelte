<script>
  import { scopedJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import { ADMIN_NAV } from '../lib/config/navigation';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import KpiCard from '../lib/components/ui/KpiCard.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';

  export let navigate = () => {};

  let loading = true;
  let error = '';
  let activeCount = 0;
  let income = 0;
  let plans = [];
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true;
    error = '';
    try {
      const id = $activeServiceId;
      const [act, inc, planList] = await Promise.all([
        scopedJson('/api/reports/active-by-plan', id),
        scopedJson('/api/reports/income-by-plan', id),
        scopedJson('/api/plans?active_only=true', id),
      ]);
      if (seq !== loadSeq) return;
      activeCount = act.reduce((n, r) => n + r.active_subscriptions, 0);
      income = inc.reduce((n, r) => n + r.total_income, 0);
      plans = planList;
    } catch (e) {
      if (seq === loadSeq) error = e.message;
    } finally {
      if (seq === loadSeq) loading = false;
    }
  }

  $: $activeServiceId, load();

  const shortcuts = ADMIN_NAV.filter((i) => i.id !== 'dashboard').slice(0, 6);
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Resumen"
  subtitle="Estado del servicio seleccionado en el panel."
/>

<div class="grid-4">
  <KpiCard label="Suscripciones activas" value={loading ? '—' : activeCount} hint="Estados trialing y active" tone="accent" />
  <KpiCard label="Ingresos cobrados" value={loading ? '—' : money(income)} hint="Pagos aprobados" />
  <KpiCard label="Planes activos" value={loading ? '—' : plans.length} hint="Disponibles en este servicio" />
  <KpiCard label="Servicio" value={$activeService ? $activeService.name : 'Todos'} hint={$activeService ? $activeService.slug : 'Vista consolidada'} />
</div>

<div class="grid-2" style="margin-top:18px;">
  <section class="panel">
    <div class="panel-header"><div><h2>Accesos rapidos</h2><p class="muted">Lo mas usado del servicio activo</p></div></div>
    <div class="shortcuts">
      {#each shortcuts as item}
        <button class="secondary" on:click={() => navigate(item.path)}>{item.icon} &nbsp;{item.label}</button>
      {/each}
    </div>
  </section>

  <TableCard rows={plans.length} {loading} {error} emptyMessage="Este servicio no tiene planes activos" onRetry={load}>
    <table>
      <thead><tr><th>Plan</th><th class="num">Precio</th><th class="num">Descuento anual</th><th>Estado</th></tr></thead>
      <tbody>
        {#each plans as p}
          <tr><td><strong>{p.name}</strong></td><td class="num">{money(p.price)}</td><td class="num">{p.yearly_discount}%</td><td><span class="badge success">Activo</span></td></tr>
        {/each}
      </tbody>
    </table>
  </TableCard>
</div>

<style>
  .shortcuts { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
  .shortcuts button { text-align: left; }
</style>
