<script>
  import { scopedJson, apiJson, money } from '../lib/api';
  import { activeServiceId, activeService } from '../lib/stores/serviceContext';
  import PageHeader from '../lib/components/ui/PageHeader.svelte';
  import KpiCard from '../lib/components/ui/KpiCard.svelte';
  import TableCard from '../lib/components/ui/TableCard.svelte';
  import Field from '../lib/components/ui/Field.svelte';

  let incomePlan = [];
  let activePlan = [];
  let topMods = [];
  let incomeService = [];
  let activeServiceRows = [];
  let mode = 'service';
  let loading = true;
  let error = '';
  let loadSeq = 0;

  async function load() {
    const seq = ++loadSeq;
    loading = true; error = '';
    const id = mode === 'service' ? $activeServiceId : null;
    try {
      const [ip, ap, tm] = await Promise.all([
        scopedJson('/api/reports/income-by-plan', id),
        scopedJson('/api/reports/active-by-plan', id),
        scopedJson('/api/reports/top-modules', id),
      ]);
      if (seq !== loadSeq) return;
      incomePlan = ip; activePlan = ap; topMods = tm;
      if (mode === 'global') {
        const [is, as] = await Promise.all([
          apiJson('/api/reports/income-by-service'),
          apiJson('/api/reports/active-by-service'),
        ]);
        if (seq !== loadSeq) return;
        incomeService = is; activeServiceRows = as;
      }
    } catch (e) { if (seq === loadSeq) error = e.message; }
    finally { if (seq === loadSeq) loading = false; }
  }

  $: $activeServiceId, mode, load();

  $: totalIncome = incomePlan.reduce((n, r) => n + r.total_income, 0);
  $: totalActive = activePlan.reduce((n, r) => n + r.active_subscriptions, 0);
</script>

<PageHeader
  eyebrow={$activeService ? $activeService.name : 'Todos los servicios'}
  title="Reportes"
  subtitle="Ingresos, suscripciones y modulos del contexto seleccionado."
>
  <button slot="actions" class="secondary small" on:click={load}>Actualizar</button>
</PageHeader>

<div class="panel filters">
  <Field label="Alcance">
    <select bind:value={mode}>
      <option value="service">Servicio activo</option>
      <option value="global">Consolidado por servicio</option>
    </select>
  </Field>
</div>

<div class="grid-3">
  <KpiCard label="Ingresos" value={loading ? '—' : money(totalIncome)} tone="accent" />
  <KpiCard label="Suscripciones activas" value={loading ? '—' : totalActive} />
  <KpiCard label="Planes con ingresos" value={loading ? '—' : incomePlan.length} />
</div>

{#if error}
  <div class="panel"><strong>No se pudieron cargar los reportes:</strong> <span class="muted">{error}</span> <button class="secondary small" on:click={load}>Reintentar</button></div>
{:else if mode === 'global'}
  <div class="grid-2" style="margin-top:18px;">
    <TableCard rows={incomeService.length} {loading} error="" emptyMessage="No hay ingresos registrados">
      <table><thead><tr><th>Servicio</th><th class="num">Ingresos</th><th class="num">Pagos</th></tr></thead>
        <tbody>{#each incomeService as r}<tr><td><strong>{r.service_name}</strong></td><td class="num">{money(r.total_income)}</td><td class="num">{r.payments_count}</td></tr>{/each}</tbody></table>
    </TableCard>
    <TableCard rows={activeServiceRows.length} {loading} error="" emptyMessage="No hay suscripciones activas">
      <table><thead><tr><th>Servicio</th><th class="num">Activas</th></tr></thead>
        <tbody>{#each activeServiceRows as r}<tr><td><strong>{r.service_name}</strong></td><td class="num">{r.active_subscriptions}</td></tr>{/each}</tbody></table>
    </TableCard>
  </div>
{/if}

<div class="grid-2" style="margin-top:18px;">
  <TableCard rows={incomePlan.length} {loading} {error} emptyMessage="No hay ingresos en este servicio">
    <table><thead><tr><th>Plan</th><th class="num">Ingresos</th><th class="num">Pagos</th></tr></thead>
      <tbody>{#each incomePlan as r}<tr><td><strong>{r.plan_name}</strong></td><td class="num">{money(r.total_income)}</td><td class="num">{r.payments_count}</td></tr>{/each}</tbody></table>
  </TableCard>
  <TableCard rows={activePlan.length} {loading} {error} emptyMessage="No hay suscripciones activas">
    <table><thead><tr><th>Plan</th><th class="num">Activas</th></tr></thead>
      <tbody>{#each activePlan as r}<tr><td><strong>{r.plan_name}</strong></td><td class="num">{r.active_subscriptions}</td></tr>{/each}</tbody></table>
  </TableCard>
</div>

<div style="margin-top:18px;">
  <TableCard rows={topMods.length} {loading} {error} emptyMessage="No hay modulos en uso">
    <table><thead><tr><th>Modulo</th><th>Codigo</th><th class="num">Suscripciones</th></tr></thead>
      <tbody>{#each topMods as r}<tr><td><strong>{r.module_name}</strong></td><td><code>{r.module_code}</code></td><td class="num">{r.subscriptions_count}</td></tr>{/each}</tbody></table>
  </TableCard>
</div>

<style>
  .filters { padding: 14px 18px; max-width: 320px; }
</style>
