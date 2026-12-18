# Etapa 9 · Registro manual de pagos

La ampliación AMP-14 fue aprobada por Jeremies el 17/12/2026. El estado del pago se consulta en el detalle de un pedido entregado y se mantiene separado de los estados comercial y logístico.

| Caso | Restaurante propietario | Pescador del pedido | Administrador |
|---|---|---|---|
| Consultar el pago | Sí | Sí | Sí |
| Declarar método e importe acordado | Sí | 403 | 403 |
| Confirmar recepción | 403 | Sí | 403 |

## Verificación del 17/12/2026

| Comprobación | Resultado |
|---|---|
| Pytest y PostgreSQL real | **62 pruebas aprobadas** en 11,50 s. Los cuatro métodos pasaron la prueba de ciclo, importe y permisos. Se comprobó el rechazo antes de la entrega, propiedad, campos extra, duplicidad y auditoría. La suite de migraciones recorrió upgrade y downgrade. |
| Vitest | **25 pruebas aprobadas** en 10 archivos, dos nuevas de pagos. |
| Análisis estático | Ruff, TypeScript con `tsc --noEmit` y compilación Vite pasaron. |
| Proyecto Compose aislado | `pesca-etapa9-pagos-verificacion`, en 127.0.0.1:18094. PostgreSQL y RabbitMQ reales con volúmenes y credenciales exclusivas de demostración. |
| Concurrencia y persistencia | Dos declaraciones simultáneas obtuvieron 201 y 409. Dos confirmaciones obtuvieron 200 y 409. Tras reiniciar `core-api`, persistió el pago Yape confirmado de **S/ 90.25**. Coincidieron el detalle del pedido entregado y el reporte de ventas antes y después. |
| Chrome | El detalle del pago confirmado apareció con las sesiones de restaurante (390 px), pescador y administrador (1280 px), sin desborde horizontal. Las acciones de declaración y confirmación se comprobaron mediante la API y Vitest. |

Pedido de demostración `7a895aaa-c3f8-45a4-9885-6be08165e3ff`. Las cuentas, el puerto y el acceso a la clave ficticia se explican en el [README](../../README.md#etapa-9--pagos-manuales).

### Demostración manual del usuario del 17/12/2026

El usuario informó que registró la entrega de un pedido de 1 kg de caballa. El producto costó S/ 15.00 y el flete S/ 40.75, para un total acordado de S/ 55.75.

El restaurante declaró el pago por Yape y el pescador confirmó manualmente la recepción. El usuario comprobó que el pago se mostraba desde las sesiones de restaurante, pescador y administrador.

### Archivos de la etapa

| Área | Archivos |
|---|---|
| Dominio y servicio | `core-api/app/domain/entities/pagos.py`, `core-api/app/domain/interfaces/pagos.py`, `core-api/app/domain/interfaces/auth.py`, `core-api/app/application/services/pagos.py` |
| Persistencia y API | `core-api/app/infrastructure/database/modelos.py`, `core-api/app/infrastructure/repositories/pagos.py`, `core-api/app/infrastructure/repositories/auth.py`, `core-api/app/presentation/schemas/pagos.py`, `core-api/app/presentation/controllers/pagos.py`, `core-api/app/composicion.py`, `core-api/app/main.py`, `core-api/migrations/versions/0007_pagos_manuales.py` |
| Interfaz | `web/src/features/gestion/PagoPedido.tsx`, `web/src/lib/api/pagos.ts`, `web/src/pages/Pedidos.tsx` |
| Pruebas y demostración | `core-api/tests/test_pagos.py`, `core-api/tests/test_migraciones.py`, `core-api/tests/conftest.py`, `web/src/test/pagos.test.tsx`, `infra/verificacion/etapa9.py` |
| Documentación | `AGENTS.md`, `README.md`, `docs/ampliaciones-das.md`, `docs/evidencias/pagos-etapa9.md`, `docs/evidencias/README.md`, `docs/evidencias/migraciones-y-tablas.md`, `docs/diagramas/clases.puml`, `docs/diagramas/persistencia.mmd` |

## Contrato y datos

- `GET /api/v1/pedidos/{id}/pago` obtiene estado e importe y, cuando existen, método y fechas.
- `POST /api/v1/pedidos/{id}/pago` recibe exclusivamente `metodo` y devuelve HTTP 201. Admite `YAPE`, `PLIN`, `TRANSFERENCIA_BANCARIA` y `EFECTIVO_CONTRA_ENTREGA`.
- `POST /api/v1/pedidos/{id}/pago/confirmar` devuelve HTTP 200 al confirmar.
- Un pedido ajeno devuelve 404 para el rol permitido. Un pedido sin entrega, una declaración duplicada o una confirmación fuera de secuencia devuelven 409. Un método inválido o campos extra en la declaración devuelven 422.

PENDIENTE se deriva de un pedido entregado sin fila en `pagos`. El registro pasa a POR_CONFIRMAR al guardar método e importe. La fecha de confirmación produce el estado CONFIRMADO. La migración core 0007 crea `pagos` con identificador UUID, FK única al pedido, importe `NUMERIC(24,2)` y fechas UTC. El importe usa los detalles, precios y flete acordados. El cálculo conserva los redondeos de `ResumenPedido`. El ancho de la columna cubre el total agregado de precios por línea.

Las escrituras bloquean la fila del pedido antes de leer el pago. La restricción única impide una segunda fila por pedido. El pago y la auditoría se confirman en la misma transacción. Las acciones son `PAGO_REGISTRADO` y `PAGO_CONFIRMADO`. La aplicación registra la declaración y la confirmación humanas. El flujo carece de conciliación externa, edición, anulaciones o revertir confirmaciones. Los reportes siguen mostrando importes acordados de pedidos entregados.

[Registro de ampliaciones](../ampliaciones-das.md) · [Diagrama de persistencia](../diagramas/persistencia.mmd) · [Migración](../../core-api/migrations/versions/0007_pagos_manuales.py)

