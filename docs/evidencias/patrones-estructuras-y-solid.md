# Patrones, estructuras y evaluación SOLID

## Patrones que ejecuta el sistema

| Patrón | Implementación y uso verificable |
|---|---|
| Factory Method | `CreadorLotePesca.registrar` delega la creación en `crear_lote`, implementado por `LotePescaFactory`. [Código](../../core-api/app/domain/patterns/lote_pesca_factory.py). |
| Builder | `PedidoBuilder` agrega líneas y construye el resumen con costos adicionales y Strategy de flete. [Código](../../core-api/app/domain/patterns/pedido_builder.py). |
| Strategy | `EstrategiaCalculoFlete`, `FleteFijo` y `FletePorDistanciaYPeso` comparten un contrato intercambiable. `ServicioFlete` selecciona la estrategia por zona. [Código](../../core-api/app/domain/patterns/estrategia_flete.py). |
| State | `EstadoOperativo` y sus cinco subclases validan el siguiente estado del turno. Los pedidos reutilizan instancias parametrizadas de una sola clase `EstadoPedidoOperativo`. Los efectos de cada transición quedan en los servicios y los lotes usan una matriz declarativa. El patrón se limita a validar transiciones. [Turnos](../../core-api/app/domain/patterns/estado_turno.py) · [Pedidos](../../core-api/app/domain/patterns/estado_pedido.py) · [Lotes](../../core-api/app/domain/entities/lotes.py). |
| Observer distribuido | Las suscripciones de restaurantes observan especies. RabbitMQ distribuye eventos de oferta y el consumidor materializa avisos por preferencia. [Topología](../../infra/mensajeria/topologia.py) · [Consumidor](../../notifications/servicio/mensajes.py). |
| Transactional Outbox | El evento se inserta con la operación de negocio. El relay usa confirmación del broker. La transacción local del consumidor registra el identificador procesado y los avisos. [Relay](../../outbox-relay/main.py) · [Pedidos](../../core-api/app/application/services/pedidos.py). |
| Repository y Unit of Work | Protocolos de dominio y una sesión transaccional por unidad de trabajo para las escrituras del core. [Contratos](../../core-api/app/domain/interfaces/auth.py) · [Composición](../../core-api/app/composicion.py) · [Transacción](../../core-api/app/infrastructure/repositories/auth.py). |

No se atribuyen patrones GoF adicionales a la mera presencia de módulos o componentes. Se estudió el uso alternativo de índices SQL o una caché compartida para reducir el costo del catálogo. PostgreSQL y el AVL auxiliar conforman la implementación en ejecución. La plataforma no depende de un motor externo para calcular caminos.

## Complejidad efectiva

| Estructura o algoritmo | Implementación | Tiempo y espacio auxiliar |
|---|---|---|
| FIFO enlazada | [ColaTurnosFIFO](../../core-api/app/domain/structures/cola_turnos.py) | Encolar, retirar y consultar frente O(1). N turnos almacenan O(N). Reconstruir una cola desde turnos persistidos cuesta O(N) más la consulta y el bloqueo de PostgreSQL. |
| Pila enlazada | [PilaBorradoresPedido](../../core-api/app/domain/structures/pila_borradores_pedido.py) | Apilar, consultar y desapilar O(1). Reconstruir desde H instantáneas cuesta O(H), más materializar cada instantánea y la lectura de PostgreSQL. |
| AVL | [IndiceCatalogoAVL](../../core-api/app/domain/structures/indice_catalogo_avl.py) | Inserción O(log N), giro O(1), construcción por inserciones O(N log N) y O(N) espacio. El rango inspecciona O(log N + K) nodos, con delegación de generadores de hasta O(log N) niveles por oferta. Cada consulta de catálogo vuelve a cargar las ofertas elegibles, reconstruir el árbol y aplicar filtros y paginación en memoria. El recorrido sin rango visita N nodos. |
| Grafos | [GrafoLogistico](../../core-api/app/domain/structures/grafo_logistico.py) | Lista de adyacencia con mapas internos y espacio O(V + E). Insertar conexión O(1) promedio. BFS y DFS O(V + E). DFS puede mantener O(E) pendientes en el peor caso por las referencias repetidas. |
| Dijkstra | [GrafoLogistico.dijkstra](../../core-api/app/domain/structures/grafo_logistico.py) | Usa `heapq` como montículo binario auxiliar y relajación propia sobre la lista de adyacencia. BFS reutiliza `ColaTurnosFIFO`. O((V + E) log V) para un grafo simple y O(V + E) memoria con entradas obsoletas en el montículo. `ServicioRutas.para_zona` puede repetir el cálculo por cada candidato de la zona. |
| Reportes | [ReportesSQL](../../core-api/app/infrastructure/repositories/reportes.py) | PostgreSQL agrupa y pagina los resultados. Sin selectividad, el agregado inspecciona todas las coincidencias. El ordenamiento, agrupación y subconsultas dependen del plan y de los índices. El detalle de cada lote en un pedido agrega consultas proporcionales a sus líneas. |

Los benchmarks, volúmenes y límites están en [pruebas y rendimiento](pruebas-y-rendimiento.md).

## Principios SOLID

| Principio | Evidencia | Límite observado |
|---|---|---|
| Responsabilidad única | Controladores reciben y validan solicitudes, los servicios coordinan casos, los repositorios hacen consultas. | `ServicioPedidos` concentra despacho, inventario e historial. Una futura extracción debe preservar la transacción y el orden de bloqueo. |
| Abierto y cerrado | Las estrategias implementan el mismo protocolo y se seleccionan por zona. | Registrar una nueva estrategia hoy exige modificar la configuración y la composición. Las matrices de State se modifican al introducir transiciones. |
| Sustitución de Liskov | Las dos estrategias tienen las mismas entradas y producen un importe en soles verificable bajo el mismo contrato. | Los Protocol son estructurales. No existe una suite de conformidad para múltiples backends de repositorios. |
| Segregación de interfaces | Los contratos separan sesión, usuarios, lotes, pedidos, logística y reportes. | El protocolo `Transaccion` agrupa todos los repositorios y algunas pruebas sustituyen el conjunto para un solo caso. |
| Inversión de dependencias | Los casos de uso reciben la fábrica `AbrirTransaccion` y se montan con adaptadores SQL en `composicion.py`. | La infraestructura de reportes conoce los modelos de varios módulos de `pesca_core`. Los contratos internos de notificaciones dependen de la disponibilidad del core. |
