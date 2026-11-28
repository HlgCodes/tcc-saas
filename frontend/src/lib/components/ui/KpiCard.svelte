<script>
  export let label = '';
  export let value = '';
  export let hint = '';
  export let tone = 'default';
</script>

<div class="kpi {tone}">
  <span class="label">{label}</span>
  <strong>{value}</strong>
  {#if hint}<span class="hint">{hint}</span>{/if}
</div>

<style>
  .kpi { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 18px; box-shadow: var(--shadow-sm); display: flex; flex-direction: column; gap: 6px; }
  .label { color: var(--muted); font-size: 12px; font-weight: 600; }
  strong { font-size: 24px; letter-spacing: -.02em; }
  .hint { color: var(--muted); font-size: 11px; }
  .kpi.accent { border-color: color-mix(in srgb, var(--accent) 35%, var(--line)); background: linear-gradient(180deg, var(--accent-soft), var(--surface)); }
</style>
