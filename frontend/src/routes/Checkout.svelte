<script>
  import { apiJson, money } from '../lib/api';
  import { notify } from '../lib/stores/toasts';
  import Field from '../lib/components/ui/Field.svelte';

  export let navigate = () => {};
  export let serviceSlug = '';

  let service = null;
  let step = 1;
  let plans = [];
  let selectedPlan = null;
  let billing = 'monthly';
  let viewBilling = 'monthly';
  let customerForm = { name: '', contact_name: '', email: '' };
  let redirectUrl = '';
  let subscription = null;
  let error = '';
  let loading = false;
  let recommendedId = null;

  $: paymentAmount = selectedPlan
    ? (billing === 'yearly'
        ? selectedPlan.price * 12 * (1 - (selectedPlan.yearly_discount || 0) / 100)
        : selectedPlan.price)
    : 0;

  async function loadPlans() {
    try {
      const params = new URLSearchParams(window.location.search);
      const legacySlug = params.get('service');
      const slug = serviceSlug || legacySlug;
      const all = await apiJson('/api/services');

      // Cada servicio tiene su propio checkout: se entra por #/c/<slug>.
      // La raiz redirige al primero activo y nunca mezcla catalogos.
      if (!slug) {
        if (all.length) navigate(`/c/${all[0].slug}`);
        return;
      }
      if (legacySlug && !serviceSlug) {
        navigate(`/c/${legacySlug}`);
        return;
      }
      service = all.find((s) => s.slug === slug && s.is_active) || null;
      if (!service) {
        error = 'Este checkout no esta disponible.';
        return;
      }
      const query = new URLSearchParams({ active_only: 'true', service_id: String(service.id) });
      plans = (await apiJson(`/api/plans?${query}`)).sort((a, b) => a.price - b.price);
      recommendedId = plans.length >= 2 ? plans[Math.floor(plans.length / 2)].id : null;

      const email = params.get('email');
      if (email) customerForm.email = email;
      const planId = params.get('plan');
      if (planId) {
        const p = plans.find((x) => String(x.id) === String(planId));
        if (p) { selectedPlan = p; step = 2; }
      }
      redirectUrl = params.get('redirect') || '';
    } catch (e) {
      error = e.message;
    }
  }

  function selectPlan(p) {
    selectedPlan = p;
    billing = viewBilling;
    step = 2;
  }

  async function submitCustomer() {
    if (!customerForm.name || !customerForm.contact_name || !customerForm.email) {
      error = 'Completa todos los campos.';
      return;
    }
    loading = true; error = '';
    try {
      const customer = await apiJson('/api/customers', { method: 'POST', body: JSON.stringify(customerForm) });
      subscription = await apiJson('/api/subscriptions', {
        method: 'POST',
        body: JSON.stringify({ customer_id: customer.id, plan_id: selectedPlan.id, auto_renew: true }),
      });
      step = 3;
    } catch (e) { error = e.message; }
    finally { loading = false; }
  }

  async function pagarManual() {
    try {
      await apiJson('/api/payments', {
        method: 'POST',
        body: JSON.stringify({ subscription_id: subscription.id, amount: paymentAmount, method: 'transfer', status: 'paid', reference: `MANUAL-${Date.now()}` }),
      });
      step = 4;
      if (redirectUrl) setTimeout(() => { window.location.href = redirectUrl; }, 1500);
    } catch (e) { notify(e.message, 'error'); }
  }

  async function pagarWompi() {
    try {
      const reference = `sub-${subscription.id}-${Date.now()}`;
      const data = await apiJson('/api/wompi/signature', { method: 'POST', body: JSON.stringify({ reference, amount: paymentAmount }) });
      await apiJson('/api/payments', {
        method: 'POST',
        body: JSON.stringify({ subscription_id: subscription.id, amount: paymentAmount, method: 'wompi', status: 'pending', reference }),
      });
      localStorage.setItem('tcc_last_reference', reference);
      localStorage.setItem('tcc_checkout_service', serviceSlug);
      window.location.href = data.checkout_url;
    } catch (e) { notify(e.message, 'error'); }
  }

  $: serviceSlug, loadPlans();
</script>

<div class="checkout">
  <div class="steps">
    {#each ['Plan', 'Datos', 'Pago', 'Listo'] as label, i}
      <div class="step" class:done={step > i + 1} class:current={step === i + 1}><span>{i + 1}</span>{label}</div>
    {/each}
  </div>

  {#if step === 1}
    <div class="hero">
      {#if service}<div class="eyebrow">{service.name}</div>{/if}
      <h1>Elige tu plan</h1>
      <p class="muted">Selecciona el plan que mejor se adapte a tu negocio.</p>
    </div>

    <div class="segmented">
      <button class:active={viewBilling === 'monthly'} on:click={() => (viewBilling = 'monthly')}>Mensual</button>
      <button class:active={viewBilling === 'yearly'} on:click={() => (viewBilling = 'yearly')}>
        Anual {plans[0]?.yearly_discount ? `(-${plans[0].yearly_discount}%)` : ''}
      </button>
    </div>

    {#if error}<p class="error">{error}</p>{/if}

    <div class="plans">
      {#each plans as p}
        <article class:featured={p.id === recommendedId} class="plan">
          {#if p.id === recommendedId}<span class="tag">Recomendado</span>{/if}
          <h2>{p.name}</h2>
          <div class="amount">
            {#if viewBilling === 'monthly'}
              <strong>{money(p.price)}</strong><span>/ mes</span>
            {:else}
              <strong>{money(p.price * 12 * (1 - (p.yearly_discount || 0) / 100))}</strong><span>/ año</span>
              <small>{p.yearly_discount}% de descuento sobre {money(p.price)}/mes</small>
            {/if}
          </div>
          <ul>
            <li>✓ Hasta {p.max_businesses} cliente{p.max_businesses > 1 ? 's' : ''}</li>
            <li>✓ {p.max_products == null ? 'Productos ilimitados' : `Hasta ${p.max_products} productos`}</li>
            {#each p.modules as m}<li>✓ {m.name}</li>{/each}
          </ul>
          <button on:click={() => selectPlan(p)}>Seleccionar</button>
        </article>
      {/each}
      {#if plans.length === 0}<div class="panel muted">No hay planes disponibles en este momento.</div>{/if}
    </div>
  {:else if step === 2}
    <div class="narrow panel">
      <h1>Tus datos</h1>
      <p class="muted">Plan seleccionado: <strong>{selectedPlan.name}</strong></p>
      {#if error}<p class="error">{error}</p>{/if}
      <Field label="Nombre del negocio"><input bind:value={customerForm.name} /></Field>
      <Field label="Persona de contacto"><input bind:value={customerForm.contact_name} /></Field>
      <Field label="Email"><input type="email" bind:value={customerForm.email} /></Field>
      <div class="row" style="margin-top:16px;">
        <button class="secondary" on:click={() => (step = 1)}>Atrás</button>
        <button on:click={submitCustomer} disabled={loading}>{loading ? 'Procesando...' : 'Continuar'}</button>
      </div>
    </div>
  {:else if step === 3}
    <div class="narrow panel">
      <h1>Confirmar y pagar</h1>
      <p class="muted">Plan <strong>{selectedPlan.name}</strong> para {customerForm.name}</p>
      <div class="billing-options">
        <label class="checkbox"><input type="radio" bind:group={billing} value="monthly" /> Mensual ({money(selectedPlan.price)})</label>
        <label class="checkbox"><input type="radio" bind:group={billing} value="yearly" /> Anual ({money(selectedPlan.price * 12 * (1 - (selectedPlan.yearly_discount || 0) / 100))})</label>
      </div>
      <div class="total"><span>Total a pagar</span><strong>{money(paymentAmount)}</strong></div>
      <div class="row" style="margin-top:16px;">
        <button on:click={pagarWompi}>Pagar con Wompi</button>
        <button class="secondary" on:click={pagarManual}>Registrar pago manual</button>
        <button class="ghost" on:click={() => (step = 2)}>Atrás</button>
      </div>
    </div>
  {:else if step === 4}
    <div class="narrow panel done">
      <div class="tick">✓</div>
      <h1>Suscripcion creada</h1>
      <p>Tu suscripción <strong>#{subscription.id}</strong> está activa y tu factura fue saldada.</p>
      {#if redirectUrl}<p class="muted">Redirigiendo de vuelta a tu cuenta...</p>
      {:else}<button on:click={() => navigate(`/c/${serviceSlug}`)}>Nueva suscripción</button>{/if}
    </div>
  {/if}
</div>

<style>
  .checkout { max-width: 1100px; margin: 0 auto; }
  .steps { display: flex; justify-content: center; gap: 26px; margin-bottom: 34px; }
  .step { display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 12px; font-weight: 600; }
  .step span { width: 22px; height: 22px; border-radius: 50%; border: 1px solid var(--line-strong); display: grid; place-items: center; font-size: 11px; }
  .step.current { color: var(--text); }
  .step.current span { background: var(--ink); color: #fff; border-color: var(--ink); }
  .step.done span { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }
  .hero { text-align: center; margin-bottom: 22px; }
  .eyebrow { color: var(--accent); font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-bottom: 6px; }
  .hero h1 { font-size: 32px; margin-bottom: 6px; }
  .segmented { display: flex; justify-content: center; margin-bottom: 28px; }
  .segmented button { border-radius: 0; }
  .segmented button:first-child { border-radius: 8px 0 0 8px; }
  .segmented button:last-child { border-radius: 0 8px 8px 0; }
  .segmented button.active { background: var(--accent); border-color: var(--accent); }
  .plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 18px; align-items: stretch; }
  .plan { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); padding: 26px; display: flex; flex-direction: column; position: relative; }
  .plan.featured { background: var(--ink); color: #fff; border-color: var(--ink); box-shadow: var(--shadow); }
  .tag { position: absolute; top: 18px; right: 18px; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; border: 1px solid rgba(255,255,255,.5); border-radius: 999px; padding: 3px 9px; }
  .plan h2 { margin: 4px 0 14px; }
  .amount strong { font-size: 30px; letter-spacing: -.03em; }
  .amount span { color: var(--muted); font-size: 13px; margin-left: 4px; }
  .plan.featured .amount span { color: #b9b9c4; }
  .amount small { display: block; color: var(--muted); font-size: 11px; margin-top: 2px; }
  .plan ul { list-style: none; padding: 0; margin: 18px 0; line-height: 1.9; font-size: 13px; }
  .plan button { margin-top: auto; width: 100%; }
  .plan.featured button { background: #fff; color: var(--ink); border-color: #fff; }
  .plan.featured button:hover { background: var(--surface-3); }
  .narrow { max-width: 560px; margin: 0 auto; }
  .billing-options { margin: 16px 0; }
  .total { display: flex; justify-content: space-between; align-items: baseline; border-top: 1px solid var(--line); padding-top: 14px; }
  .total strong { font-size: 24px; }
  .error { color: var(--danger); font-weight: 600; }
  .done { text-align: center; }
  .tick { width: 48px; height: 48px; border-radius: 50%; background: var(--success-soft); color: var(--success); display: grid; place-items: center; font-size: 24px; margin: 0 auto 14px; }
</style>
