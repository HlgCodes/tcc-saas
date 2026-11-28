<script>
  import ServiceSwitcher from './ServiceSwitcher.svelte';
  import Breadcrumbs from './Breadcrumbs.svelte';
  import { token, clearToken, goTo } from '../../api';

  export let route = '/admin';

  function adminEmail(value) {
    if (!value) return 'Administrador';
    try {
      const payload = JSON.parse(atob(value.split('.')[1]));
      return payload.email || 'Administrador';
    } catch (_) {
      return 'Administrador';
    }
  }

  function logout() {
    clearToken();
    goTo('/admin/login');
  }
</script>

<header class="topbar">
  <div class="left">
    <ServiceSwitcher />
    <div class="crumbs-wrap"><Breadcrumbs {route} /></div>
  </div>
  <div class="right">
    <div class="user"><span class="avatar">{adminEmail($token)[0].toUpperCase()}</span><span class="email">{adminEmail($token)}</span></div>
    <button class="ghost small" on:click={logout}>Salir</button>
  </div>
</header>

<style>
  .topbar { height: var(--topbar-height); background: var(--surface); border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 0 28px; position: sticky; top: 0; z-index: 20; }
  .left, .right { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .user { display: flex; align-items: center; gap: 8px; }
  .avatar { width: 30px; height: 30px; border-radius: 50%; background: var(--ink); color: #fff; display: grid; place-items: center; font-weight: 700; font-size: 12px; }
  .email { font-size: 12px; color: var(--muted); max-width: 190px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  @media (max-width: 1200px) { .email { display: none; } }
  @media (max-width: 880px) { .topbar { padding: 0 14px; } .crumbs-wrap { display: none; } }
</style>
