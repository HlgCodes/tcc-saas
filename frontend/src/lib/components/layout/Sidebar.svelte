<script>
  import { ADMIN_NAV, NAV_GROUPS } from '../../config/navigation';
  import { activeService } from '../../stores/serviceContext';

  export let route = '/admin';
  export let navigate = () => {};
</script>

<aside class="sidebar">
  <button class="brand" on:click={() => navigate('/admin')}>
    <span class="logo">H</span>
    <span><strong>HlgCodes</strong><small>Suscripciones</small></span>
  </button>

  <nav aria-label="Navegacion principal">
    {#each NAV_GROUPS as group}
      <div class="group">
        <div class="group-label">{group}</div>
        {#each ADMIN_NAV.filter((i) => i.group === group) as item}
          <a
            href="#{item.path}"
            class:active={route === item.path}
            aria-current={route === item.path ? 'page' : undefined}
            on:click|preventDefault={() => navigate(item.path)}
          >
            <span class="icon">{item.icon}</span>
            <span>{item.label}</span>
          </a>
        {/each}
      </div>
    {/each}
  </nav>

  <div class="sidebar-footer">
    <div class="context">
      <small>Servicio activo</small>
      <strong>{$activeService ? $activeService.name : 'Todos los servicios'}</strong>
    </div>
    <button class="ghost" on:click={() => navigate($activeService ? `/c/${$activeService.slug}` : '/')}>Ver checkout publico</button>
  </div>
</aside>

<style>
  .sidebar { width: var(--sidebar-width); background: var(--ink); color: #d7d7de; display: flex; flex-direction: column; height: 100vh; position: sticky; top: 0; }
  .brand { display: flex; align-items: center; gap: 10px; background: transparent; border: 0; color: #fff; padding: 18px 20px; text-align: left; border-radius: 0; }
  .brand:hover { background: rgba(255,255,255,.06); }
  .logo { width: 32px; height: 32px; border-radius: 8px; background: #fff; color: var(--ink); display: grid; place-items: center; font-weight: 800; font-size: 17px; flex: none; }
  .brand strong { display: block; font-size: 14px; letter-spacing: -.01em; }
  .brand small { display: block; color: #9b9ba8; font-size: 11px; }
  nav { flex: 1; overflow-y: auto; padding: 8px 10px 20px; }
  .group { margin-bottom: 18px; }
  .group-label { color: #73737f; font-size: 10px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 0 12px; margin-bottom: 6px; }
  nav a { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-radius: 8px; color: #c9c9d2; text-decoration: none; font-size: 13px; font-weight: 550; margin-bottom: 2px; }
  nav a:hover { background: rgba(255,255,255,.06); color: #fff; }
  nav a.active { background: #fff; color: var(--ink); font-weight: 700; }
  .icon { width: 18px; text-align: center; font-size: 14px; opacity: .85; }
  .sidebar-footer { padding: 16px; border-top: 1px solid rgba(255,255,255,.1); }
  .context { background: rgba(255,255,255,.06); border-radius: 8px; padding: 10px 12px; margin-bottom: 8px; }
  .context small { display: block; color: #8f8f9c; font-size: 10px; text-transform: uppercase; letter-spacing: .07em; }
  .context strong { font-size: 13px; color: #fff; }
  .sidebar-footer .ghost { color: #b9b9c4; width: 100%; text-align: left; }
  .sidebar-footer .ghost:hover { color: #fff; background: rgba(255,255,255,.06); }
  @media (max-width: 880px) { .sidebar { width: 68px; } .brand span:last-child, nav a span:last-child, .group-label, .sidebar-footer { display: none; } nav a { justify-content: center; } }
</style>
