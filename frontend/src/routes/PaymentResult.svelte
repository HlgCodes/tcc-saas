<script>
  import { apiJson } from '../lib/api';
  import Field from '../lib/components/ui/Field.svelte';

  export let navigate = () => {};

  let status = 'idle';
  let message = '';
  let transactionId = '';
  let attempts = 0;
  let lastReference = '';
  const maxAttempts = 8;

  async function verify() {
    if (!transactionId) {
      status = 'error';
      message = 'Ingresa el ID de la transaccion que aparece en la pantalla de Wompi.';
      return;
    }
    status = 'checking';
    attempts += 1;
    try {
      const data = await apiJson(`/api/wompi/verify/${encodeURIComponent(transactionId)}`);
      if (!data.ok || !data.found) {
        if (attempts < maxAttempts) { setTimeout(verify, 3000); return; }
        status = 'pending';
        message = 'La transaccion aun no aparece en Wompi. Vuelve a intentar en unos minutos.';
        return;
      }
      if (data.status === 'APPROVED') {
        status = 'approved';
        message = data.updated ? 'Tu pago fue aprobado y tu suscripcion esta activa.' : 'Tu pago ya estaba registrado.';
      } else if (['DECLINED', 'VOIDED', 'ERROR'].includes(data.status || '')) {
        status = 'declined';
        message = 'El pago fue rechazado. Intenta con otro metodo.';
      } else if (attempts < maxAttempts) {
        setTimeout(verify, 3000);
      } else {
        status = 'pending';
        message = 'El pago esta pendiente de confirmacion por Wompi.';
      }
    } catch (e) {
      status = 'error';
      message = e.message;
    }
  }

  function goHome() {
    const slug = localStorage.getItem('tcc_checkout_service');
    navigate(slug ? `/c/${slug}` : '/');
    history.replaceState({}, '', location.pathname);
  }

  lastReference = localStorage.getItem('tcc_last_reference') || '';
  const params = new URLSearchParams(location.search);
  const id = params.get('id') || params.get('transaction_id');
  if (id) { transactionId = id; verify(); }
</script>

<div class="narrow panel">
  {#if status === 'checking'}
    <div class="mark">↻</div>
    <h1>Verificando pago</h1>
    <p class="muted">Consultando el estado de la transaccion en Wompi.</p>
    <div class="progress"><div style="width: {(attempts / maxAttempts) * 100}%"></div></div>
    <p class="muted small">{attempts} de {maxAttempts} intentos · {transactionId}</p>
  {:else if status === 'approved'}
    <div class="mark success">✓</div>
    <h1>Pago aprobado</h1>
    <p>{message}</p>
    <p class="muted small">Transaccion: {transactionId}</p>
    <button on:click={goHome}>Volver al inicio</button>
  {:else if status === 'declined'}
    <div class="mark danger">!</div>
    <h1>Pago rechazado</h1>
    <p>{message}</p>
    <button on:click={goHome}>Intentar de nuevo</button>
  {:else if status === 'pending'}
    <div class="mark warning">◷</div>
    <h1>Pago pendiente</h1>
    <p>{message}</p>
    <div class="row" style="justify-content:center;">
      <button on:click={() => { attempts = 0; verify(); }}>Verificar de nuevo</button>
      <button class="secondary" on:click={goHome}>Volver al inicio</button>
    </div>
  {:else}
    <h1>Resultado del pago</h1>
    {#if status === 'error'}<p class="error">{message}</p>{/if}
    <p class="muted">Copia el <strong>ID de la transaccion</strong> de la pantalla de Wompi y verifica tu pago:</p>
    {#if lastReference}<p class="muted small">Referencia: <code>{lastReference}</code></p>{/if}
    <Field label="ID de la transaccion">
      <input bind:value={transactionId} placeholder="1135440-..." on:keydown={(e) => e.key === 'Enter' && (attempts = 0, verify())} />
    </Field>
    <div class="row" style="justify-content:center; margin-top:14px;">
      <button on:click={() => { attempts = 0; verify(); }}>Verificar pago</button>
      <button class="secondary" on:click={goHome}>Volver al inicio</button>
    </div>
  {/if}
</div>

<style>
  .narrow { max-width: 540px; margin: 40px auto; text-align: center; }
  .mark { width: 52px; height: 52px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); display: grid; place-items: center; font-size: 24px; margin: 0 auto 16px; }
  .mark.success { background: var(--success-soft); color: var(--success); }
  .mark.danger { background: var(--danger-soft); color: var(--danger); }
  .mark.warning { background: var(--warning-soft); color: var(--warning); }
  .progress { height: 6px; border-radius: 999px; background: var(--surface-3); overflow: hidden; margin: 18px 0 8px; }
  .progress div { height: 100%; background: var(--accent); transition: width .3s ease; }
  .row { display: flex; gap: 10px; }
  .small { font-size: 12px; }
  .error { color: var(--danger); font-weight: 600; }
  .narrow :global(label) { text-align: left; }
</style>
