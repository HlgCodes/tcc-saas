<script>
  export let status = '';
  const variants = {
    paid: 'success', approved: 'success', active: 'success', true: 'success',
    pending: 'warning', trialing: 'warning', open: 'warning',
    failed: 'danger', declined: 'danger', voided: 'danger', error: 'danger',
    past_due: 'danger', cancelled: 'neutral', expired: 'neutral', void: 'neutral',
    false: 'neutral',
  };
  const labels = {
    paid: 'Pagado', approved: 'Aprobado', active: 'Activo', true: 'Activo',
    pending: 'Pendiente', trialing: 'Prueba', open: 'Abierta',
    failed: 'Fallido', declined: 'Rechazado', voided: 'Anulado', error: 'Error',
    past_due: 'Vencido', cancelled: 'Cancelado', expired: 'Expirado', void: 'Anulada',
    false: 'Inactivo',
  };
  $: key = String(status ?? '').toLowerCase();
  $: variant = variants[key] || 'neutral';
  $: label = labels[key] || status || '-';
</script>

<span class="badge {variant}"><span class="dot"></span>{label}</span>
