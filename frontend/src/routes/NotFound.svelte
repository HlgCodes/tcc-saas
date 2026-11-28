<script>
  export let navigate = () => {};
</script>

<div class="panel empty">
  <div class="code">404</div>
  <h1>Pagina no encontrada</h1>
  <p class="muted">La ruta solicitada no existe en este panel.</p>
  <button on:click={() => navigate('/')}>Ir al checkout</button>
</div>

<style>
  .empty { text-align: center; padding: 70px 20px; }
  .code { font-size: 56px; font-weight: 800; color: var(--line-strong); letter-spacing: -.04em; }
</style>
