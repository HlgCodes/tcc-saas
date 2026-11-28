<script>
  import { token, goTo } from '../../api';
  import Toaster from '../ui/Toaster.svelte';
  import ConfirmDialog from '../ui/ConfirmDialog.svelte';
</script>

<div class="public">
  <header>
    <div class="brand"><span class="logo">H</span><strong>HlgCodes</strong></div>
    {#if $token}<button class="ghost small" on:click={() => goTo('/admin')}>Panel de administracion</button>{/if}
  </header>
  <main><slot /></main>
</div>
<Toaster />
<ConfirmDialog />

<style>
  .public { min-height: 100vh; background: var(--surface-2); }
  header { height: 64px; background: var(--surface); border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; padding: 0 24px; position: sticky; top: 0; z-index: 20; }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo { width: 30px; height: 30px; border-radius: 8px; background: var(--ink); color: #fff; display: grid; place-items: center; font-weight: 800; }
  main { max-width: 1100px; margin: 0 auto; padding: 32px 20px 60px; }
</style>
