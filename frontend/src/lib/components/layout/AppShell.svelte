<script>
  import Sidebar from './Sidebar.svelte';
  import Topbar from './Topbar.svelte';
  import Toaster from '../ui/Toaster.svelte';
  import ConfirmDialog from '../ui/ConfirmDialog.svelte';

  export let route = '/admin';
  export let navigate = () => {};
</script>

<div class="shell">
  <Sidebar {route} {navigate} />
  <div class="workspace">
    <Topbar {route} />
    <main><slot /></main>
  </div>
</div>
<Toaster />
<ConfirmDialog />

<style>
  .shell { display: flex; min-height: 100vh; }
  .workspace { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  main { padding: 26px 28px 48px; max-width: 1440px; width: 100%; margin: 0 auto; }
  @media (max-width: 880px) { main { padding: 18px 14px 36px; } }
</style>
