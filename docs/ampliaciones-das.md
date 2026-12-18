# Registro de ampliaciones del DAS

El DAS v0.3 APA7 es el documento principal gestionado externamente. El PDF v0.1 del repositorio se conserva como referencia histórica. Los registros previos conservan su numeración.

| ID | Decisión vigente |
|---|---|
| AMP-01 | Sesiones persistidas, JWT de 15 minutos y renovación mediante token opaco rotatorio en cookie HttpOnly. |
| AMP-02 | Teléfono y fechas de usuario, resultado de autenticación tipado y esquemas Pydantic. |
| AMP-03 | Nginx enruta `/api/v1/` y `/api/notificaciones/v1/`. |
| AMP-04 | Puerto 80 interno y `WEB_PORT` configurable en el anfitrión. |
| AMP-05 | Alta administrativa mediante CLI autorizado. |
| AMP-06 | Estado operativo de embarcación derivado del último turno. |
| AMP-07 | Validación interna REST de sesiones para notificaciones en Etapa 6. |

## AMP-08 — Base de integración aislada

**Aprobada por Vanguard Core el 30/11/2026.** Para comprobar migraciones, transacciones y restricciones de PostgreSQL, se habilita en desarrollo la base `pesca_core_test` con rol exclusivo mediante `CREATE_TEST_DB=true`. Se consideraron SQLite y reutilizar la base comercial. La base aislada reproduce el motor de producción y requiere inicializar un volumen de desarrollo con la opción habilitada. Las pruebas verifican base y rol antes de modificar datos. Afecta a RNF15 y a las vistas de datos y despliegue del DAS.

## AMP-11 — Detección de reutilización de refresh

**Aprobada por Vanguard Core el 30/11/2026.** La migración 0001 incorpora `sesiones.refresh_hashes_usados` como lista JSONB obligatoria, inicialmente vacía. Conserva hashes SHA-256 de credenciales rotadas durante la vigencia absoluta de la sesión. Se consideró una tabla adicional para el historial. La lista permite serializar rotación y revocación con un bloqueo sobre la propia sesión. La reutilización confirmada revoca la sesión y se persiste antes de responder 401. Afecta a RF09, CU11, PF09, RNF07 y RNF08. Después de verificar la implementación corresponde actualizar la vista de datos (tabla 77) y el diagrama de autenticación del DAS.

## Aplicación de las decisiones en la Etapa 2

- **AMP-01, AMP-02 y AMP-11.** El cambio de contraseña, la desactivación y el cambio de rol revocan las sesiones en la transacción que registra el cambio. El perfil utiliza los campos aprobados para usuarios.
- **AMP-05 y RD20.** La gestión ordinaria permite intercambiar los roles comerciales y activar o desactivar sus cuentas. Las cuentas administrativas se protegen en esta interfaz y el alta administrativa se conserva por CLI.
- **AMP-06.** La revisión 0002 registra embarcaciones sin campo de estado. La lectura toma el último ciclo por fecha de solicitud e ID cuando está disponible y devuelve «Registrada» en ausencia de ciclos. La escritura de turnos y AMP-10 quedan para su etapa.
- **RNF16 y tabla 77.** La revisión 0002 agrega registros de auditoría del DAS. Se guardan con sus cambios, con descripciones sin contraseñas, hashes, tokens ni valores de contacto.

## Aplicación de las decisiones en la Etapa 3

- **AMP-06, RD08 y RD15.** La revisión 0003 incorpora ciclos persistidos. La cola de atención se ordena por el número asignado dentro de la transacción. Una restricción parcial permite a lo sumo un turno activo por embarcación. El estado de la embarcación se deriva del ciclo más reciente.
- **RNF01 y RNF16.** La cola auxiliar enlazada se reconstruye desde PostgreSQL al autorizar el atraque. Las solicitudes, transiciones y cambios de especies y periodos se registran en la auditoría existente.
- **AMP-10.** Continúa pendiente de ratificación. La revisión utiliza las tres tablas previstas en el DAS.

## Aplicación de las decisiones en la Etapa 4

- **ADR07, ADR11 y tabla 77.** La revisión 0004 crea las cuatro tablas comerciales y de eventos previstas. El sobre versionado se guarda en JSONB con el cambio comercial. La entrega de eventos se difiere a la Etapa 6.
- **AMP-06 y reglas de lotes.** La procedencia se obtiene del ciclo completado y su embarcación. La publicación habilita comercialmente al lote según la tabla de estados del DAS. El catálogo verifica además la vigencia de la especie y la disponibilidad de inventario.
- **Índice AVL y trazabilidad inicial.** La clave combina precio por kg e ID para permitir precios repetidos. El índice se reconstruye desde una lectura de ofertas de PostgreSQL. Los movimientos y la auditoría se guardan con cada operación y se conservan al retirar un lote.

## Aplicación de las decisiones en la Etapa 5

- **CU06, CU16–CU18 y ADR09.** La revisión 0005 utiliza las tablas del DAS para pedidos, detalles, destinos, historial y cambios de borrador. El bloqueo de pedido y de existencias evita dobles compromisos. La cantidad física se conserva hasta el despacho.
- **CU07 y alcance ratificado para la entrega.** El flete usa parámetros de referencia por zona configurados por el operador. El cálculo de rutas mediante grafos corresponde a la Etapa 7. El DAS carece de importes y distancias operativas ratificadas. Véase el registro de inconsistencias.
- **ADR07.** Los eventos de estado reutilizan el Outbox de Etapa 4. Se guardan junto con el historial, los ajustes de compromiso y la auditoría. La entrega de mensajes queda para la Etapa 6.

## Aplicación de las decisiones en la Etapa 6

- **AMP-07 y ADR14.** Las rutas internas verifican la sesión y comprueban las especies mediante una clave de servicio independiente. Nginx excluye esas rutas. El servicio de notificaciones tiene una migración propia y su persistencia permanece en pesca_notifications.
- **ADR07, Observer y Outbox.** El intermediario distribuye eventos persistentes. Se confirma la entrega al relay antes de actualizar el Outbox y se confirma el consumo después del commit. La PK del evento procesado hace idempotente la creación de avisos.
- **Tabla 78.** Los avisos de ofertas se dirigen a suscripciones activas al momento de procesar el evento. Los avisos de pedido se dirigen a la contraparte de la transición. Retrasos de 1, 5 y 15 segundos y una DLQ gobiernan la recuperación. Se usan las tablas aprobadas del DAS.


## Aplicación de las decisiones en la Etapa 7

- **RF05, RF18 y CU07 / CU19.** El usuario ratificó Dijkstra para distancias no negativas. El grafo usa listas de adyacencia, soporta BFS y DFS y se reconstruye desde destinos y conexiones persistidos. Para la zona se selecciona el destino alcanzable más cercano al DPA. Se conserva la distancia configurada para zonas antiguas sin nodos y se exige una ruta calculada para despachar.
- **Strategy y RD17–RD18.** El flete fijo o por distancia y peso se calcula con Decimal. Se documentaron valores de demostración y puntos referenciales para Lima Sur y Lima Centro. El costo acordado se conserva al enviar el pedido y permanece congelado si cambia la red.
- **RF21, CU20, ADR07 y tabla 77.** La revisión 0006 usa las tablas del DAS y registra una copia del recorrido en el despacho. La salida libera el compromiso y descuenta el físico bajo bloqueo. La entrega registra su fecha sin afectar existencias. Ambas transiciones agregan historial y auditoría y usan el Outbox existente para avisar al comprador y al pescador.
- **Demostración aislada.** El flujo de verificación usa cuentas y operaciones de prueba en un proyecto Docker independiente; la migración local instala únicamente la red referencial. AMP-09 y AMP-10 mantienen su estado previo.


## Aplicación de las decisiones en la Etapa 8

- **RF20, RF23 y RF24.** Reportes y trazabilidad reutilizan las tablas comerciales existentes. Los permisos se evalúan en el core y las consultas filtran la propiedad antes de agregar o devolver datos. La auditoría completa se limita al administrador.
- **ADR08.** El punto de entrada único limita los intentos de login por dirección de conexión. La respuesta 429 conserva el formato JSON y añade Retry-After. La rotación sin invalidación global y el bloqueo por cuenta siguen como deuda.
- **AMP-09 en el alcance autorizado.** El comando explícito prepara un proyecto Compose aislado con credenciales y volúmenes propios, carga un flujo ficticio usando las API de negocio y etiqueta la interfaz. Una ejecución posterior reutiliza la venta de demostración ya registrada. El modo de verificación usa otro proyecto aislado.
- **Compatibilidad.** Se actualizaron los paquetes de Python que registraban avisos en la auditoría inicial y se verificó el cliente de pruebas contra Starlette. Los resultados y el alcance de seguridad se registran en docs/evidencias/.


## AMP-12 · Trazabilidad mediante registros existentes

Cierre documental del 03/12/2026. En RF20 y CU09, CU23 y CU24, `ServicioReportes` y `ReportesSQL` reconstruyen procedencia y operaciones a partir de lotes, ciclos, embarcaciones, inventario, movimientos, pedidos, auditoría y despacho, según el rol. La alternativa histórica de una entidad persistida aparte queda como vista de diseño. Las fuentes de negocio conservan la autoridad sobre los datos y sus permisos. AMP-10 sigue pendiente de ratificación.

## AMP-13 · Organización interna simplificada de notifications

Cierre documental del 03/12/2026. Para ADR06, ADR07 y ADR14, `app.py` concentra rutas y consultas de avisos y suscripciones. `servicio/base.py`, `identidad.py` y `mensajes.py` separan conexión, identidad y mensajería. Se registra una organización más pequeña que la variante por paquetes del core. El servicio conserva su base, su consumidor AMQP y la validación interna según AMP-07.

## AMP-14 · Registro manual de pagos

**Aprobada por Jeremies el 17/12/2026.** La Etapa 9 amplía el seguimiento de pedidos entregados. La funcionalidad se incorpora al core y se adapta al detalle de pedidos en web.

- **Decisión.** Un único pago por pedido entregado. El restaurante propietario declara Yape, Plin, transferencia bancaria o efectivo contra entrega. Se deriva el importe acordado en Decimal y se guarda una copia. El pescador del pedido confirma la recepción y el administrador consulta. El estado de pago se deriva de la fila y sus fechas independientemente del pedido.
- **Alternativas consideradas.** Guardar el método y estado en pedidos, usar un servicio separado o integrar una pasarela. El registro separado en `pesca_core` permite preservar el flujo comercial y auditar cambios bajo la misma transacción.
- **Consecuencias.** Migración reversible 0007 y tres rutas REST de pagos. El sistema registra acciones manuales, sin procesamiento de dinero ni datos bancarios. Los importes de reportes conservan su significado. Se utiliza auditoría existente.
- **Trazabilidad.** Se añade el requisito de la ampliación sin atribuirlo al DAS original. Reutiliza RD09 por propiedad, RD17–RD18 por el cálculo y conservación del total, RNF08 por autorización, RNF16 por auditoría y ADR02, ADR05 y ADR08. El detalle del pedido (CU18) gana una sección de pago. Las vistas de clases, persistencia y contrato incorporan el registro como extensión a las figuras históricas 9A y 26B. [Contrato y datos](evidencias/pagos-etapa9.md)
