# Correspondencia UML con el código

Las figuras corresponden al PDF histórico. La numeración de v0.3 APA7 se confirma en el documento externo. Las filas agrupan responsabilidades sin presuponer una clase por cada nombre previsto.

| Figura histórica | Diseño previsto | Símbolos y módulo real |
|---|---|---|
| 7 | Usuario, rol y sesión | `Usuario`, `RolUsuario`, `Sesion` en `domain/entities/{usuario,sesion}.py`. `UsuarioORM` y `SesionORM` en `infrastructure/database/modelos.py`. |
| 7 | Autenticación y gestores | `ServicioAutenticacion`, `ResultadoAutenticacion`, `hash_refresh` en `application/services/autenticacion.py`. `GestorJWT` y `GestorContrasenas` en `infrastructure/security/gestores.py`. |
| 7, 19 | Embarcación y estados de turno | `Embarcacion`, `TurnoDesembarque`, `ServicioDesembarque`, `ColaTurnosFIFO`, `NodoCola`. `EstadoOperativo` y cinco subclases en `domain/patterns/estado_turno.py`. |
| 8A | Especies, lote y Factory Method | `Especie`, `RestriccionEspecie`, `ServicioEspecies`, `LotePesca`, `ServicioLotes`, `CreadorLotePesca` y `LotePescaFactory`. Módulos `desembarque.py`, `lotes.py` y `lote_pesca_factory.py`. |
| 8B | Inventario y movimientos | `Inventario`, `MovimientoInventario`, `TipoMovimiento` en `domain/entities/lotes.py`. Ajustes en `ServicioLotes` y operaciones comerciales en `ServicioPedidos._mover_existencias`. |
| 8C | ServicioCatalogo, índice, ServicioTrazabilidad | `ServicioLotes.catalogo`, `IndiceCatalogoAVL` y `NodoAVL`. `ServicioReportes.traza_lote`, `traza_pedido` y `ReportesSQL` cubren la trazabilidad. |
| 9A, 21 | Pedido, Builder, pila y State | `Pedido`, `DetallePedido`, `PedidoBuilder`, `PilaBorradoresPedido` y `NodoBorrador`. `EstadoPedidoOperativo` y `ESTADOS_PEDIDO` en `domain/patterns/estado_pedido.py`. |
| 9B | Strategy y flete | `EstrategiaCalculoFlete`, `FleteFijo`, `FletePorDistanciaYPeso`, `ServicioFlete` en `domain/patterns/estrategia_flete.py`. |
| 9C | Grafo, rutas y ServicioDespachos | `GrafoLogistico`, `ServicioRutas`, `NodoLogistico`, `AristaLogistica`, `RutaDistribucion`, `Despacho`. La coordinación de despacho ocurre en `ServicioPedidos.cambiar_estado` y persiste mediante `LogisticaSQL`. |
| 10A | EventoDominio, registro y publicador | Diccionario v1, `RegistroOutboxORM`, `PublicadorOutbox` en `infrastructure/events/outbox.py` y funciones de `outbox-relay/main.py`. |
| 10B | Consumidor, suscripciones y avisos | `Consumidor`, `Sobre`, `Oferta`, `Pedido` y `procesar` en `notifications/servicio/mensajes.py`. Rutas y SQL de suscripciones y avisos en `notifications/app.py`. |
| 11A | Administración y auditoría | `ServicioAdministracion`, `ServicioPerfiles`, `ServicioAuditoria` y `RegistroAuditoria`. Módulos `gestion.py` y `auditoria.py`. |
| 11B | Reportes | `ServicioReportes`, `FiltrosReporte`, `Reporte`, `RepositorioReportes` y `ReportesSQL`. Módulos `reportes.py` en aplicación, dominio e infraestructura. |

[Árbol del core](../../core-api/app/) · [Notifications](../../notifications/) · [Diagramas fuente](../diagramas/README.md)
