# TCC — Gestión de suscripciones y planes para HlgCodes

Prototipo académico del **Trabajo Final Colaborativo y Contextualizado (TCC)** del
**Curso Libre de Python** (Universidad de Cartagena – Programas a Distancia).

**Autores:** Haider Lopez Guerrero (`hlopezg@unicartagena.edu.co`) y Ferneix Bello
Zúñiga (`fbelloz@unicartagena.edu.co`).  
**Fecha:** 28 de noviembre de 2026.

---

## Problema y solución

HlgCodes ofrece varios servicios digitales (CatalogQR, QR Generator y MotoLedger) con
planes de suscripción y módulos distintos. La administración estaba dispersa: los
recursos se mezclaban entre servicios, no había un checkout público independiente por
producto y faltaba control centralizado de suscripciones, pagos y vencimientos.

El prototipo resuelve esto con:

- Un **panel de administración único** con selector de servicio activo: planes,
  módulos, clientes, suscripciones, pagos, facturas y reportes se filtran por servicio.
- Un **checkout público por servicio**, sin selector y sin exponer los demás productos.
- **Aislamiento real** de recursos: cada plan y módulo pertenece a un servicio.
- Flujo completo de **suscripción → pago → factura → reportes**, con pagos Wompi
  sandbox (también modo manual).

## Características

- CRUD de servicios, planes y módulos por servicio (unicidad de nombres/códigos por servicio).
- Suscripción en `trialing` con factura abierta automática.
- Cambio de plan con prorrateo **dentro del mismo servicio**, cancelación y renovación.
- Registro de pagos que salda facturas y activa suscripciones.
- Marcado de suscripciones vencidas y conciliación de pagos pendientes.
- Reportes de ingresos y suscripciones activas por plan y por servicio, y módulos más usados.
- Auditoría de acciones administrativas.
- Autenticación JWT con contraseñas bcrypt y RBAC en rutas sensibles.
- Wompi sandbox: firma de integridad, Web Checkout, verificación por polling y webhook opcional.
- Panel con navegación agrupada, breadcrumbs, estados de carga/vacío/error, toasts y
  confirmaciones.
- 22 pruebas automatizadas.

## Arquitectura

```mermaid
flowchart TB
  U[Visitante / Administrador] --> F[Frontend Svelte + Vite]
  F --> A[API REST FastAPI + Pydantic]
  A --> D[Dominio SQLAlchemy: reglas de negocio]
  D --> DB[(PostgreSQL)]
  A --> W[Wompi sandbox]
  A --> AUTH[JWT + bcrypt + RBAC]
```

- **Backend:** FastAPI, Pydantic, SQLAlchemy, PostgreSQL, PyJWT, bcrypt, Wompi.
- **Frontend:** Svelte 5, Vite, router por hash, componentes compartidos.
- **Base de datos:** PostgreSQL; en pruebas se usa SQLite.
- **Orquestación:** Docker Compose y scripts `start.sh` / `stop.sh`.

## Modelo de datos

```mermaid
erDiagram
  SERVICE ||--o{ PLAN : tiene
  SERVICE ||--o{ MODULE : tiene
  SERVICE ||--o{ SUBSCRIPTION : posee
  PLAN ||--o{ SUBSCRIPTION : genera
  PLAN }o--o{ MODULE : plan_modules
  CUSTOMER ||--o{ SUBSCRIPTION : contrata
  SUBSCRIPTION ||--o{ PAYMENT : recibe
  SUBSCRIPTION ||--o{ INVOICE : emite
  PAYMENT }o--|| INVOICE : salda
  ADMIN_USER ||--o{ AUDIT_LOG : registra
  WEBHOOK_EVENT ||--o{ PAYMENT : idempotencia
```

Entidades principales: `Service`, `Plan`, `Module`, `Customer`, `Subscription`,
`Payment`, `Invoice`, `WebhookEvent`, `AuditLog` y `AdminUser`, más la tabla N:M
`plan_modules`. `Plan.service_id`, `Module.service_id` y `Subscription.service_id`
garantizan el aislamiento.

## Estructura del repositorio

```
backend/
  app/
    main.py          # app FastAPI, CORS, health
    database.py      # engine y sesiones
    models.py        # entidades ORM y relaciones
    schemas.py       # esquemas Pydantic
    crud.py          # reglas de negocio y reportes
    auth.py          # JWT + bcrypt
    wompi.py         # firma y checksum
    migrate.py       # migración ligera e idempotente
    routers/         # endpoints REST y auth
  tests/             # 22 pruebas
  seed.py            # datos de demostración
  Dockerfile
frontend/
  src/
    App.svelte       # router y shells
    lib/             # API, stores, componentes y navegación
    routes/          # checkout, pago, login y panel admin
  Dockerfile
docker-compose.yml             # demo local
docker-compose.dokploy.yml     # despliegue con Compose
start.sh / stop.sh
```

## Ejecución local

Requisito: Docker Desktop (o Docker + Compose).

```bash
docker compose up -d --build
```

| Servicio | URL |
|---|---|
| Panel de administración | http://localhost:5173/#/admin |
| Checkout CatalogQR | http://localhost:5173/#/c/catalogqr |
| Checkout QR Generator | http://localhost:5173/#/c/qr-generator |
| Checkout MotoLedger | http://localhost:5173/#/c/motoledger |
| Documentación de la API | http://localhost:8000/docs |
| Health check | http://localhost:8000/api/health |

**Credenciales de demostración:** `admin@hlgcodes.dev` / `Admin123!`.

Para detener:

```bash
docker compose down
```

También se puede ejecutar sin Docker con `./start.sh` y `./stop.sh`.

## Pruebas

```bash
cd backend && python -m pytest -q     # 22 tests en verde
cd frontend && npm run build          # build de producción
```

La suite cubre dominio (12), autenticación/RBAC (6) y Wompi (4), incluyendo reglas
de aislamiento multi-servicio.

## Datos de prueba

`python seed.py` en `backend/` carga:

- 3 servicios: CatalogQR, QR Generator y MotoLedger.
- 10 módulos y 7 planes con precios reales de demostración.
- 3 negocios, 3 suscripciones, 2 pagos y sus facturas.

El seed es destructivo: recarga los datos al iniciar el contenedor.

## Variables de entorno

La plantilla está en `backend/.env.example` (sin valores reales). Para la demo local
no es necesario crear un `.env`; el compose ya define valores de prueba. Para Wompi
sandbox, configurar las variables `WOMPI_SANDBOX_*`.

## Alcance

Este es un **prototipo académico funcional**, no un sistema de producción. Entre el
trabajo futuro están: unificar el importe facturado con el ciclo anual, cobrar módulos
adicionales y prorrateo, consultar Wompi en la conciliación, hacer idempotente el seed,
agregar pruebas E2E, portal del cliente, exportación PDF/CSV y dunning completo.
