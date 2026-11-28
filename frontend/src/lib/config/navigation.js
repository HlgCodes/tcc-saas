// Unica fuente de verdad de la navegacion del panel de administracion.
export const ADMIN_NAV = [
  { id: 'dashboard', path: '/admin', label: 'Resumen', icon: '◫', group: 'General', description: 'Estado del servicio activo' },
  { id: 'services', path: '/admin/servicios', label: 'Servicios', icon: '▦', group: 'Catalogo', description: 'Servicios que gestionas' },
  { id: 'plans', path: '/admin/planes', label: 'Planes', icon: '◈', group: 'Catalogo', description: 'Planes y precios del servicio' },
  { id: 'modules', path: '/admin/modulos', label: 'Modulos', icon: '◇', group: 'Catalogo', description: 'Funcionalidades del servicio' },
  { id: 'customers', path: '/admin/clientes', label: 'Clientes', icon: '☻', group: 'Operacion', description: 'Negocios registrados' },
  { id: 'subscriptions', path: '/admin/suscripciones', label: 'Suscripciones', icon: '↻', group: 'Operacion', description: 'Altas, cambios y renovaciones' },
  { id: 'payments', path: '/admin/pagos', label: 'Pagos', icon: '₡', group: 'Operacion', description: 'Transacciones y verificacion' },
  { id: 'invoices', path: '/admin/facturas', label: 'Facturas', icon: '▤', group: 'Operacion', description: 'Facturacion del servicio' },
  { id: 'audit', path: '/admin/auditoria', label: 'Auditoria', icon: '≡', group: 'Gobierno', description: 'Registro de acciones' },
  { id: 'reports', path: '/admin/reportes', label: 'Reportes', icon: '▥', group: 'Gobierno', description: 'Ingresos y suscripciones' },
];

export const NAV_GROUPS = ['General', 'Catalogo', 'Operacion', 'Gobierno'];

export function routeInfo(path) {
  return ADMIN_NAV.find((item) => item.path === path) || null;
}
