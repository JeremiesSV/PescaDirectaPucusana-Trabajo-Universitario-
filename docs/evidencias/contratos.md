# Contratos internos y eventos

Inventario del código. Todas las rutas internas usan `X-Servicio-Clave`. El router queda fuera de OpenAPI y Nginx bloquea el acceso público. [Proveedor](../../core-api/app/presentation/controllers/interno.py) · [Cliente interno](../../notifications/servicio/identidad.py) · [Consumidor REST](../../notifications/app.py)

| REST v1 | Entrada | Salida 200 | Proveedor → consumidor |
|---|---|---|---|
| `POST /internal/v1/sesiones/validar` | Bearer y cabecera de servicio, sin cuerpo | `usuario_id` UUID y `rol` vigente | `validar_sesion` → `identificar` |
| `GET /internal/v1/especies` | `pagina` (1), `tamano` (20, máximo 100), `busqueda` | `items[]` de especies activas con `id`, `nombre`, `categoria`, `activa`; más `total`, `pagina`, `tamano` | `listar_especies` → `especies` |
| `POST /internal/v1/especies/nombres` | Lista JSON de hasta 100 UUID | Mapa UUID → nombre para las especies encontradas, incluidas inactivas | `nombres_especies` → `suscripciones` |
| `GET /internal/v1/especies/{id}` | UUID de especie | `id`, `nombre`, `categoria`, `activa` de especie activa | `obtener_especie` → `suscribir` |

El rechazo de la clave devuelve 401 con `X-Servicio-Rechazado: 1`. El cliente de notifications lo convierte en 503, al igual que los fallos de transporte y las respuestas 5xx. Una sesión inválida devuelve 401, una cuenta desactivada 403 y el detalle de una especie inexistente o inactiva 404.

## AMQP

Sobre v1 con `evento_id` UUID, `tipo`, `version`, `ocurrido_en` ISO 8601 con zona, `correlacion_id` UUID y objeto `datos`. El relay publica persistentemente al exchange topic durable `pdp.eventos`, con clave igual al tipo. La cola durable `pdp.notificaciones` recibe ambos tipos.

| Evento v1 | Datos que emite core | Productor | Consumidor y efecto |
|---|---|---|---|
| `lote.publicado` | UUID `lote_id`, `especie_id`, `pescador_id`, `desembarque_id` | `ServicioLotes._transicion` | `DatosOferta` valida lote y especie. `procesar` avisa a las suscripciones activas. Los dos identificadores extra no intervienen en el consumo. |
| `pedido.estado_actualizado` | UUID `pedido_id`, `comprador_id`, `pescador_id` y `estado` | `ServicioPedidos.cambiar_estado` | `DatosPedido` valida el estado. Pendiente y cancelado avisan al pescador. Confirmado, rechazado y en preparación avisan al comprador. En tránsito y entregado avisan a ambos. |

Estados admitidos: `PENDIENTE`, `CONFIRMADO`, `RECHAZADO`, `CANCELADO`, `EN_PREPARACION`, `EN_TRANSITO`, `ENTREGADO`. El relay marca publicado tras la confirmación del broker. El consumidor registra evento y avisos en una sola transacción antes del ACK. Las colas de reintento tienen TTL de 1, 5 y 15 segundos. Los mensajes inválidos o con reintentos agotados pasan a `pdp.notificaciones.fallidos`. [Lotes](../../core-api/app/application/services/lotes.py) · [Pedidos](../../core-api/app/application/services/pedidos.py) · [Relay](../../outbox-relay/main.py) · [Consumidor](../../notifications/servicio/mensajes.py) · [Topología](../../infra/mensajeria/topologia.py)
