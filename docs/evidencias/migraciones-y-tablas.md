# Migraciones y tablas definitivas de esta entrega

El entorno de desarrollo aplica migraciones explícitas. Las filas de prueba y de demostración se crean en volúmenes separados. Etapa 8 agrega consultas y protección en Nginx sobre los modelos existentes.

| Base | Revisión | Tablas creadas | Complementos |
|---|---|---|---|
| `pesca_core` | [0001](../../core-api/migrations/versions/0001_usuarios_y_sesiones.py) | `usuarios`, `sesiones` | UUID, rol, correo único, refresh hash y rotación. |
| `pesca_core` | [0002](../../core-api/migrations/versions/0002_embarcaciones_y_auditoria.py) | `embarcaciones`, `registros_auditoria` | Matrícula única, auditoría con responsable y entidad. |
| `pesca_core` | [0003](../../core-api/migrations/versions/0003_desembarque_y_especies.py) | `turnos_desembarque`, `especies`, `restricciones_especie` | Orden FIFO persistido, un turno activo por embarcación y periodo válido. |
| `pesca_core` | [0004](../../core-api/migrations/versions/0004_lotes_inventario_outbox.py) | `lotes_pesca`, `inventarios`, `movimientos_inventario`, `registros_outbox` | Una existencia por lote, cantidades válidas y entrega asíncrona. |
| `pesca_core` | [0005](../../core-api/migrations/versions/0005_pedidos_y_borradores.py) | `destinos_logisticos`, `pedidos`, `detalles_pedido`, `cambios_borrador`, `historial_pedido` | Vincula el movimiento a un pedido y conserva precios acordados. |
| `pesca_core` | [0006](../../core-api/migrations/versions/0006_logistica.py) | `aristas_logisticas`, `rutas_distribucion`, `despachos` | Ruta con copia del recorrido, salida y entrega, red referencial inicial. |
| `pesca_notifications` | [0001](../../notifications/migrations/versions/0001_notificaciones.py) | `suscripciones`, `notificaciones`, `eventos_procesados` | Deduplicación por evento y avisos propios. |

La Etapa 9 añade `pagos` en [`0007`](../../core-api/migrations/versions/0007_pagos_manuales.py) según AMP-14. El diccionario de sesiones y las revisiones anteriores se conservan.

Alembic mantiene su tabla `alembic_version` en cada base. `pesca_core_test` reproduce las 19 tablas comerciales y técnicas de core en un proyecto de pruebas separado, sin acceso a las bases operativas. Notifications utiliza exclusivamente su base. El relay tiene acceso de lectura y actualización por columna únicamente al Outbox. El alcance de permisos se comprueba usando PostgreSQL real en [etapa8.py](../../infra/verificacion/etapa8.py).


## Diccionario de sesiones

La revisión core 0001 define nueve columnas. Los valores de renovación se guardan como hashes SHA-256 hexadecimales.

| Columna | Tipo PostgreSQL | Nulabilidad y restricciones |
|---|---|---|
| `id` | UUID | PK `pk_sesiones`. Viaja como `sid` del JWT. |
| `usuario_id` | UUID | NOT NULL. FK `fk_sesiones_usuario_id` a `usuarios.id`. |
| `refresh_token_hash` | CHAR(64) | NOT NULL y UNIQUE `uq_sesiones_refresh_token_hash`. |
| `fecha_creacion` | TIMESTAMPTZ | NOT NULL. |
| `fecha_expiracion` | TIMESTAMPTZ | NOT NULL. Vencimiento absoluto. |
| `fecha_revocacion` | TIMESTAMPTZ | NULL mientras la sesión no haya sido revocada. |
| `motivo_revocacion` | VARCHAR(40) | NULL o `CIERRE_SESION`, `ROTACION_REUTILIZADA`, `CUENTA_DESACTIVADA`, `CAMBIO_ROL`, `ADMIN`. |
| `agente_usuario` | VARCHAR(255) | NULL. |
| `refresh_hashes_usados` | JSONB | NOT NULL, defecto `[]`. CHECK de tipo array, AMP-11. |

Índices `ix_sesiones_usuario_id` e `ix_sesiones_fecha_expiracion`. La aplicación asigna los identificadores y fechas obligatorias. [Migración 0001](../../core-api/migrations/versions/0001_usuarios_y_sesiones.py)
