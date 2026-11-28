<script>
  export let label = '';
  export let hint = '';
</script>

<label class="field">
  {#if label}<span>{label}</span>{/if}
  <slot />
  {#if hint}<small>{hint}</small>{/if}
</label>

<style>
  .field { display: block; margin-bottom: 12px; }
  .field > span { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; }
  small { display: block; color: var(--muted); font-size: 11px; margin-top: 4px; }
</style>
