# Matriz de trazabilidad · Etapa 8

Revisión individual contra las referencias numeradas del DAS v0.1 histórico. El DAS v0.3 APA7 externo es el documento principal. La evaluación indica qué se comprobó y separa las observaciones de inspección del resultado ejecutado. Véase el [acta de verificación](verificacion-cierre.md).

**Clave de evidencia.** U = prueba unitaria automatizada. A = prueba automatizada de API o componente, con PostgreSQL aislado cuando corresponda. I = integración automatizada por guion contra servicios Docker. M = inspección visual manual de resultados de navegador. E = lectura estática de implementación o análisis de complejidad. P = medición de rendimiento controlada. Los módulos de Pytest que mezclan pruebas de dominio y de API se marcan U+A.

## Requerimientos funcionales

| RF | Función | CU | Implementación | Prueba del DAS y evidencia | Evaluación |
| --- | --- | --- | --- | --- | --- |
| RF01 | Registro y publicación | CU02 | [Servicio lotes](../../core-api/app/application/services/lotes.py) | PF01 · [U+A · lotes](../../core-api/tests/test_lotes.py) | Verificado. Ingreso y publicación reales. |
| RF02 | Turnos FIFO | CU01, CU14 | [Servicio desembarque](../../core-api/app/application/services/desembarque.py) | PF02 · [A · desembarque_integracion](../../core-api/tests/test_desembarque_integracion.py) | Verificado. Atención, permisos y carrera por turno activo. |
| RF03 | Suscripciones y alertas | CU04, CU05 | [API de notificaciones](../../notifications/app.py) | PF03 · [I · etapa6](../../infra/verificacion/etapa6.py) | Verificado. Entrega, baja y duplicados. |
| RF04 | Pedidos personalizados | CU06 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF04 · [U+A · pedidos](../../core-api/tests/test_pedidos.py) | Verificado. Builder y envío transaccional. |
| RF05 | Flete estimado | CU07 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF05 · [U · logistica](../../core-api/tests/test_logistica.py) | Verificado. Strategy unitaria y cotización con distancia del grafo referencial en [I · etapa7](../../infra/verificacion/etapa7.py). |
| RF06 | Historial de capturas | CU09, CU24 | [Servicio reportes](../../core-api/app/application/services/reportes.py) | PF06 · [A · reportes](../../core-api/tests/test_reportes.py) | Verificado para historial propio, fecha y UUID de especie. La búsqueda por nombre o matrícula de embarcación se comprobó por inspección estática. |
| RF07 | Búsqueda e índice | CU08 | [Servicio lotes](../../core-api/app/application/services/lotes.py) | PF07 · [U+A · lotes](../../core-api/tests/test_lotes.py) | Verificado. El catálogo busca por especie, embarcación y UUID del lote. |
| RF08 | Registro de usuarios | CU10 | [Servicio usuarios](../../core-api/app/application/services/usuarios.py) | PF08 · [A · auth](../../core-api/tests/test_auth.py) | Verificado. Dos roles y validación. |
| RF09 | Autenticación | CU11 | [Servicio autenticacion](../../core-api/app/application/services/autenticacion.py) | PF09 · [A · auth](../../core-api/tests/test_auth.py) | Verificado. Acceso, renovación y cierre. |
| RF10 | Perfiles y permisos | CU12, CU25 | [Servicio gestion](../../core-api/app/application/services/gestion.py) | PF10 · [A · gestion](../../core-api/tests/test_gestion.py) | Verificado. Propiedad, modificaciones y revocación. |
| RF11 | Embarcaciones | CU13 | [Servicio gestion](../../core-api/app/application/services/gestion.py) | PF11 · [A · gestion](../../core-api/tests/test_gestion.py) | Verificado. Registro, matrícula única y propietario. |
| RF12 | Estados de desembarque | CU14 | [Servicio desembarque](../../core-api/app/application/services/desembarque.py) | PF12 · [A · desembarque_integracion](../../core-api/tests/test_desembarque_integracion.py) | Verificado. Transiciones y auditoría. |
| RF13 | Catálogo disponible | CU08 | [Servicio lotes](../../core-api/app/application/services/lotes.py) | PF13 · [U+A · lotes](../../core-api/tests/test_lotes.py) | Verificado. Publicación y existencias comprobadas. |
| RF14 | Inventario | CU15, CU17 | [Servicio lotes](../../core-api/app/application/services/lotes.py) | PF14 · [U+A · pedidos](../../core-api/tests/test_pedidos.py) | Verificado para compromiso y liberación en Pytest. Despacho concurrente en [I · etapa7](../../infra/verificacion/etapa7.py). |
| RF15 | Borradores | CU16 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF15 · [U+A · pedidos](../../core-api/tests/test_pedidos.py) | Verificado. Guardar, deshacer y conservar historial operativo. |
| RF16 | Confirmación | CU17 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF16 · [U+A · pedidos](../../core-api/tests/test_pedidos.py) | Aceptación, permisos y sobreventa probados. La rama de rechazo se comprueba por inspección del State y el servicio. |
| RF17 | Estados de pedido | CU18 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF17 · [I · etapa7](../../infra/verificacion/etapa7.py) | Verificado. Desde borrador a entregado y prohibición de cancelar tras salida. |
| RF18 | Rutas | CU19 | [Servicio logistica](../../core-api/app/application/services/logistica.py) | PF18 · [U · logistica](../../core-api/tests/test_logistica.py) | Verificado. BFS, DFS y camino mínimo. |
| RF19 | Restricciones | CU03 | [Servicio desembarque](../../core-api/app/application/services/desembarque.py) | PF19 · [U+A · lotes](../../core-api/tests/test_lotes.py) | Verificado. Bloqueo de publicación ante restricción vigente. |
| RF20 | Trazabilidad | CU09, CU23, CU24 | [Servicio reportes](../../core-api/app/application/services/reportes.py) | PF20 · [I · etapa8](../../infra/verificacion/etapa8.py) | Verificado. Origen, operaciones, movimientos, auditoría y ruta según rol. |
| RF21 | Despachos | CU20 | [Servicio pedidos](../../core-api/app/application/services/pedidos.py) | PF21 · [I · etapa7](../../infra/verificacion/etapa7.py) | Verificado. Salida concurrente y entrega. |
| RF22 | Notificaciones | CU05 | [API de notificaciones](../../notifications/app.py) | PF22 · [I · etapa8](../../infra/verificacion/etapa8.py) | Verificado. Consulta propia, lectura y persistencia. |
| RF23 | Panel administrativo | CU21 | [Panel](../../web/src/pages/Panel.tsx) | PF23 · [A · app](../../web/src/test/app.test.tsx) | Los tests de UI verifican renderizado y restricciones con respuestas simuladas. Las cifras persistidas se observaron en la [evidencia de navegador](capturas.md). |
| RF24 | Reportes | CU22 | [Servicio reportes](../../core-api/app/application/services/reportes.py) | PF24 · [I · etapa8](../../infra/verificacion/etapa8.py) | El guion verifica cifras por rol y compras. Las fechas, estado inválido, especie y paginación se verifican en [A · reportes](../../core-api/tests/test_reportes.py). |

## Requerimientos no funcionales

| RNF | Aspecto | Evidencia | Evaluación |
| --- | --- | --- | --- |
| RNF01 | FIFO y LIFO | [U · desembarque_dominio](../../core-api/tests/test_desembarque_dominio.py), [U+A · pedidos](../../core-api/tests/test_pedidos.py) | Verificado en el alcance citado. Las pruebas comprueban comportamiento de las operaciones. El coste O(1) de la operación individual se deriva por inspección de punteros. Reconstruir n entradas añade O(n) y la consulta SQL. |
| RNF02 | Modificabilidad | [U · logistica](../../core-api/tests/test_logistica.py) | Verificado en el alcance citado. Las dos estrategias cumplen el contrato. La composición registra las nuevas estrategias. |
| RNF03 | Asincronía | [I · etapa6](../../infra/verificacion/etapa6.py) | Verificado en el alcance citado. Publicación de lote y pedido con el consumidor detenido. |
| RNF04 | Portabilidad | [M · capturas de Chrome](capturas.md) | Verificado en el alcance citado. Chrome en escritorio y móvil emulado. Validación limitada a ese navegador en esta entrega. |
| RNF05 | Mantenibilidad | [E · capas y SOLID](patrones-estructuras-y-solid.md), [Ruff de cierre](verificacion-cierre.md) | Verificado en el alcance citado. Capas y Ruff comprobados. Véase evaluación SOLID. |
| RNF06 | Indexación | [U+A · lotes](../../core-api/tests/test_lotes.py) | Verificado en el alcance citado. Balance probado. El catálogo reconstruye el índice en cada consulta. |
| RNF07 | Credenciales | [U · seguridad](../../core-api/tests/test_seguridad.py), [A · auth](../../core-api/tests/test_auth.py) | Verificado en el alcance citado. Argon2id, hashes de renovación y cookies. |
| RNF08 | Autorización | [A · auth](../../core-api/tests/test_auth.py), [A · gestion](../../core-api/tests/test_gestion.py), [A · reportes](../../core-api/tests/test_reportes.py) | Verificado en el alcance citado. Roles efectivos y propiedad. ACL comprobadas por etapa8.py. |
| RNF09 | Integridad | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa7](../../infra/verificacion/etapa7.py) | Verificado en el alcance citado. Bloqueo, pruebas concurrentes y ausencia de sobreventa. |
| RNF10 | Persistencia | [I · etapa8](../../infra/verificacion/etapa8.py) | Verificado en el alcance citado. Reinicio de los seis servicios con los mismos volúmenes. |
| RNF11 | Usabilidad | [A · reportes](../../web/src/test/reportes.test.tsx), [A · app](../../web/src/test/app.test.tsx) | Parcial. Flujos y pantallas comprobados. Las pruebas de componente usan mocks y las capturas muestran un escenario. Falta evaluación con usuarios y tecnologías de asistencia. |
| RNF12 | Rendimiento de respuesta | [I · etapa8](../../infra/verificacion/etapa8.py) | Parcial. Las 200 lecturas del cierre por IPv4 terminaron en menos de 2 s, con p95 de 70,19 ms. Falta medir escrituras y escalas mayores. La ruta por nombre localhost superó 2 s en el cliente Python de Windows. |
| RNF13 | Tolerancia a fallos | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa6](../../infra/verificacion/etapa6.py) | Parcial. Outbox, transiciones repetidas y recuperación probados. Falta idempotencia general en POST de alta de borradores. |
| RNF14 | Interoperabilidad | [A · validacion_interna](../../core-api/tests/test_validacion_interna.py), [I · etapa6](../../infra/verificacion/etapa6.py) | Verificado en el alcance citado. OpenAPI, versión de eventos y API interna con autenticación de servicio. |
| RNF15 | Testeabilidad | [A · migraciones](../../core-api/tests/test_migraciones.py), [A · reportes](../../core-api/tests/test_reportes.py) | Verificado en el alcance citado. Pruebas unitarias e integración con base y rol aislados. |
| RNF16 | Auditoría | [A · gestion](../../core-api/tests/test_gestion.py), [A · desembarque_integracion](../../core-api/tests/test_desembarque_integracion.py), [A · reportes](../../core-api/tests/test_reportes.py) | Verificado en el alcance citado. Responsable, operación, fecha y entidad verificables. |
| RNF17 | Escalabilidad | [P · medición AVL](pruebas-y-rendimiento.md#avl--costo-de-reconstrucción), [riesgos](riesgos-y-limitaciones.md) | Parcial. Se caracterizó la reconstrucción AVL y se identificaron límites. Falta prueba de escalado horizontal. |
| RNF18 | Observabilidad | [A · auth](../../core-api/tests/test_auth.py), [I · etapa6](../../infra/verificacion/etapa6.py) | Verificado en el alcance citado. Salud y correlación verificadas. Relay y consumidor registran fallos sin publicar contenido sensible. |

## Reglas de dominio

| RD | Regla | Verificación |
| --- | --- | --- |
| RD01 | Embarcación y desembarque asociados | [U+A · lotes](../../core-api/tests/test_lotes.py) |
| RD02 | Restricciones impiden publicar | [U+A · lotes](../../core-api/tests/test_lotes.py) |
| RD03 | Alta solo para turno propio en DESEMBARQUE_FINALIZADO o DESPACHADA | [U+A · lotes](../../core-api/tests/test_lotes.py) |
| RD04 | Corte y empaque configurados. Hielo finito desde 0 kg y con tarifa cuando es positivo | [U+A · pedidos](../../core-api/tests/test_pedidos.py) |
| RD05 | Identificadores UUID y unicidad en BD | [A · migraciones](../../core-api/tests/test_migraciones.py), [A · gestion](../../core-api/tests/test_gestion.py) |
| RD06 | Cantidades positivas | [U+A · lotes](../../core-api/tests/test_lotes.py), [U+A · pedidos](../../core-api/tests/test_pedidos.py) |
| RD07 | Precio por kg positivo | [U+A · lotes](../../core-api/tests/test_lotes.py) |
| RD08 | Atención por FIFO | [A · desembarque_integracion](../../core-api/tests/test_desembarque_integracion.py) |
| RD09 | Propiedad de embarcaciones y lotes | [A · gestion](../../core-api/tests/test_gestion.py), [U+A · lotes](../../core-api/tests/test_lotes.py) |
| RD10 | Solo lotes solicitables y con existencias | [U+A · pedidos](../../core-api/tests/test_pedidos.py) |
| RD11 | Verificación de saldo al confirmar | [U+A · pedidos](../../core-api/tests/test_pedidos.py) |
| RD12 | Compromiso transaccional | [U+A · pedidos](../../core-api/tests/test_pedidos.py) |
| RD13 | Una afectación por operación | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa7](../../infra/verificacion/etapa7.py) |
| RD14 | Cancelación previa al despacho y liberación | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa7](../../infra/verificacion/etapa7.py) |
| RD15 | Estados válidos | [U · desembarque_dominio](../../core-api/tests/test_desembarque_dominio.py), [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa7](../../infra/verificacion/etapa7.py) |
| RD16 | Avisos según especies suscritas | [I · etapa6](../../infra/verificacion/etapa6.py) |
| RD17 | Cálculo total, servicios y transporte | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [U · logistica](../../core-api/tests/test_logistica.py) |
| RD18 | Importes congelados en el envío | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [I · etapa7](../../infra/verificacion/etapa7.py) |
| RD19 | Conservación de historial de operaciones confirmadas | [U+A · pedidos](../../core-api/tests/test_pedidos.py), [A · desembarque_integracion](../../core-api/tests/test_desembarque_integracion.py) |
| RD20 | Administración solo por CLI | [A · auth](../../core-api/tests/test_auth.py), [A · gestion](../../core-api/tests/test_gestion.py) |

## Casos de uso

| CU | Caso | RF, implementación y pruebas de referencia | Evaluación |
| --- | --- | --- | --- |
| CU01 | Solicitar turno | RF02 / PF02 | Alta del turno y control de uno activo por embarcación. |
| CU02 | Registrar y publicar lote | RF01 / PF01 | Alta de lote y publicación con turno y especie elegibles. |
| CU03 | Gestionar restricciones | RF19 / PF19 | Registro de restricciones y bloqueo de publicación con una vigente. |
| CU04 | Suscribirse a ofertas | RF03 / PF03 | Suscripción de restaurante, aviso de oferta y cancelación. |
| CU05 | Consultar notificaciones | RF03 / PF03, RF22 / PF22 | Lectura, contador y persistencia de notificaciones propias. |
| CU06 | Construir y enviar pedido | RF04 / PF04 | Personalización y envío transaccional. |
| CU07 | Calcular tarifa | RF05 / PF05 | Cálculo con Strategy y ruta referencial. |
| CU08 | Buscar y consultar productos | RF07 / PF07, RF13 / PF13 | Verificado por especie, UUID y filtros. |
| CU09 | Consultar historial y trazabilidad | RF06 / PF06, RF20 / PF20 | Procedencia, operaciones, movimientos y auditoría por rol. |
| CU10 | Registrar cuenta | RF08 / PF08 | Registro de pescador y restaurante y validación de datos. |
| CU11 | Iniciar y cerrar sesión | RF09 / PF09 | Ingreso, renovación y cierre con revocación. |
| CU12 | Administrar usuarios y perfiles | RF10 / PF10 | Gestión de rol y estado y revocación de sesiones. |
| CU13 | Registrar embarcación | RF11 / PF11 | Registro, unicidad de matrícula y propiedad. |
| CU14 | Gestionar atención y desembarque | RF02 / PF02, RF12 / PF12 | FIFO, estados y auditoría del turno. |
| CU15 | Gestionar inventario propio | RF14 / PF14 | Ajuste de inventario propio y validación de cantidades. |
| CU16 | Gestionar borradores | RF15 / PF15 | Guardar, recuperar y deshacer borradores. |
| CU17 | Aceptar o rechazar pedido | RF16 / PF16 | Aceptación y permisos probados. Rechazo comprobado por inspección estática. |
| CU18 | Consultar y gestionar estados | RF17 / PF17 | Historial, entrega y rechazo de cancelación posterior al despacho. |
| CU19 | Calcular ruta | RF18 / PF18 | Camino mínimo probado y recorrido referencial observado en el flujo. |
| CU20 | Gestionar despacho y entrega | RF21 / PF21 | Despacho concurrente, entrega e inventario consistente. |
| CU21 | Consultar panel administrativo | RF23 / PF23 | Guardián por rol, indicadores con mocks y captura con datos persistidos. |
| CU22 | Consultar reportes | RF24 / PF24 | Agregación de capturas y de compras, paginación y fechas. |
| CU23 | Consultar trazabilidad de compras | RF20 / PF20 | Trazabilidad del comprador y 404 para cuenta ajena. |
| CU24 | Consultar capturas propias | RF06 / PF06, RF20 / PF20 | Filtro de propiedad y detalle de movimientos sin auditoría administrativa. |
| CU25 | Actualizar perfil propio | RF10 / PF10 | Actualización propia y revocación al cambiar credenciales. |
