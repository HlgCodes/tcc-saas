<script>
  import { token, goTo } from './lib/api';
  import { ADMIN_NAV } from './lib/config/navigation';
  import AppShell from './lib/components/layout/AppShell.svelte';
  import PublicShell from './lib/components/layout/PublicShell.svelte';
  import Checkout from './routes/Checkout.svelte';
  import PaymentResult from './routes/PaymentResult.svelte';
  import Login from './routes/Login.svelte';
  import Dashboard from './routes/Dashboard.svelte';
  import Services from './routes/Services.svelte';
  import Plans from './routes/Plans.svelte';
  import Modules from './routes/Modules.svelte';
  import Customers from './routes/Customers.svelte';
  import Subscriptions from './routes/Subscriptions.svelte';
  import Payments from './routes/Payments.svelte';
  import Invoices from './routes/Invoices.svelte';
  import Audit from './routes/Audit.svelte';
  import Reports from './routes/Reports.svelte';
  import NotFound from './routes/NotFound.svelte';

  const components = {
    dashboard: Dashboard, services: Services, plans: Plans, modules: Modules,
    customers: Customers, subscriptions: Subscriptions, payments: Payments,
    invoices: Invoices, audit: Audit, reports: Reports,
  };

  function currentPath() {
    return (location.hash.slice(1) || '/').split('?')[0];
  }

  let route = currentPath();

  function navigate(path) {
    goTo(path);
    route = currentPath();
  }

  function sync() {
    route = currentPath();
  }

  $: isAdmin = route.startsWith('/admin');
  $: isLogin = route === '/admin/login';
  $: if (isAdmin && !isLogin && !$token) navigate('/admin/login');
  $: info = ADMIN_NAV.find((item) => item.path === route);
  $: current = info ? components[info.id] : null;
</script>

<svelte:window on:hashchange={sync} />

{#if isAdmin && !isLogin}
  <AppShell {route} {navigate}>
    {#if current}
      <svelte:component this={current} {navigate} />
    {:else}
      <NotFound {navigate} />
    {/if}
  </AppShell>
{:else}
  <PublicShell>
    {#if route === '/'}
      <Checkout {navigate} />
    {:else if route.startsWith('/c/')}
      <Checkout {navigate} serviceSlug={route.slice(3)} />
    {:else if route.startsWith('/pagos')}
      <PaymentResult {navigate} />
    {:else if isLogin}
      <Login {navigate} />
    {:else}
      <NotFound {navigate} />
    {/if}
  </PublicShell>
{/if}
