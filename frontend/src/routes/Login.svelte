<script>
  import { apiJson, setToken } from '../lib/api';
  import { notify } from '../lib/stores/toasts';
  import Field from '../lib/components/ui/Field.svelte';

  export let navigate = () => {};

  let email = '';
  let password = '';
  let error = '';
  let loading = false;

  async function login() {
    loading = true; error = '';
    try {
      const data = await apiJson('/api/auth/login', {
        method: 'POST', body: JSON.stringify({ email, password }),
      });
      setToken(data.access_token);
      notify('Bienvenido al panel');
      navigate('/admin');
    } catch (e) { error = e.message; }
    finally { loading = false; }
  }
</script>

<div class="login">
  <div class="panel">
    <div class="logo">H</div>
    <h1>Panel de administracion</h1>
    <p class="muted">Acceso para el dueño de los servicios.</p>
    {#if error}<p class="error">{error}</p>{/if}
    <Field label="Email"><input type="email" bind:value={email} placeholder="admin@hlgcodes.dev" /></Field>
    <Field label="Contrasena"><input type="password" bind:value={password} placeholder="••••••••" on:keydown={(e) => e.key === 'Enter' && login()} /></Field>
    <button on:click={login} disabled={loading || !email || !password}>{loading ? 'Ingresando...' : 'Ingresar'}</button>
  </div>
</div>

<style>
  .login { max-width: 400px; margin: 48px auto; }
  .panel { text-align: center; padding: 36px 32px; }
  .logo { width: 40px; height: 40px; border-radius: 10px; background: var(--ink); color: #fff; display: grid; place-items: center; font-weight: 800; font-size: 20px; margin: 0 auto 16px; }
  h1 { font-size: 20px; margin-bottom: 4px; }
  .panel :global(label) { text-align: left; }
  button { width: 100%; margin-top: 8px; }
  .error { color: var(--danger); font-weight: 600; }
</style>
