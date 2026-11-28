<script>
  import { confirmState, resolveConfirm } from '../../stores/toasts';
</script>

{#if $confirmState}
  <div
    class="backdrop"
    role="presentation"
    on:click={() => resolveConfirm(false)}
    on:keydown={(e) => e.key === 'Escape' && resolveConfirm(false)}
  >
    <div class="dialog" role="alertdialog" aria-modal="true" tabindex="-1" on:click|stopPropagation on:keydown|stopPropagation>
      <h2>Confirmar accion</h2>
      <p>{$confirmState.message}</p>
      <div class="actions">
        <button class="secondary" on:click={() => resolveConfirm(false)}>Cancelar</button>
        <button class="danger" on:click={() => resolveConfirm(true)}>Confirmar</button>
      </div>
    </div>
  </div>
{/if}

<style>
  .backdrop { position: fixed; inset: 0; background: rgba(11,11,15,.5); display: grid; place-items: center; z-index: 110; padding: 20px; }
  .dialog { background: var(--surface); border-radius: var(--radius-lg); box-shadow: var(--shadow); padding: 24px; width: min(420px, 100%); }
  h2 { margin-bottom: 8px; }
  p { color: var(--muted); margin-bottom: 20px; }
  .actions { display: flex; justify-content: flex-end; gap: 8px; }
</style>
