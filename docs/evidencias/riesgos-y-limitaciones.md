# Riesgos, limitaciones e inconsistencias

| Aspecto | Estado y consecuencia |
|---|---|
| Rendimiento | RNF12 se evalúa con un escenario controlado. El p95 de lecturas no representa escrituras contenciosas, volúmenes reales ni clientes remotos. |
| Catálogo | Carga las ofertas publicables y reconstruye el AVL por petición. Cada trabajador asigna su propia estructura. Los filtros de texto operan después del recorrido y la paginación no reduce el costo previo. |
| Reportes | Los agregados reflejan datos persistidos. Inventario muestra existencias actuales de los lotes registrados dentro del intervalo. Ventas suma importes acordados de entregas y no corresponde a recaudación. Los agregados y el paginado pueden observar commits distintos bajo concurrencia. |
| Geografía y tarifas | Puntos de zona y distancias referenciales. Un recorrido no ofrece navegación GPS. Las tarifas son estimaciones de demostración. El listado de paradas y la línea siguen disponibles cuando fallan las teselas. |
| Límite de acceso | Nginx aplica el límite por IP de conexión. Direcciones compartidas pueden consumir la misma cuota. El estado es local al proxy y se reinicia con él. El bloqueo por cuenta y una estrategia de rotación de JWT sin invalidación global permanecen pendientes. |
| Mensajería | La interrupción temporal retiene los eventos y el consumo es idempotente. La cola de fallidos requiere tratamiento operativo. Las operaciones protegidas de avisos dependen de la disponibilidad del core. |
| Solicitudes repetidas | Las transiciones y movimientos protegidos evitan duplicar el despacho. La creación de borradores mediante POST no tiene una clave de idempotencia de cliente. |
| Historia del desembarque | Cada turno conserva el ciclo y la auditoría conserva sus cambios. La tabla `historial_turno` continúa como AMP-10 pendiente. |
| UX | Las comprobaciones de escritorio y móvil son técnicas. Las pruebas con usuarios, lectores de pantalla y otros navegadores requieren una ronda propia. |
| Escalabilidad | La arquitectura identifica piezas escalables. No se ha probado un despliegue de varias réplicas, alta disponibilidad ni rendimiento de reportes con datos comerciales grandes. |
| Evidencia documental | Los diagramas actuales del PDF deben actualizarse conforme a [las vistas de la entrega](decisiones-y-diagramas.md). Esta entrega conserva intacto el PDF. |

El registro previo del DAS documenta el alcance referencial de flete y las tarifas sin fuente operativa. La Etapa 7 incorporó grafos y la Etapa 8 incorpora la demostración aislada. Los estados individuales están en la [matriz](matriz-trazabilidad.md). [Registro previo](../inconsistencias.md)


## Interpretaciones del cierre

- **RD03.** El alta exige un turno de la embarcación propia en `DESEMBARQUE_FINALIZADO` o `DESPACHADA`. Publicar exige que la especie siga habilitada. Los estados son evidencia del ciclo registrado. [ServicioLotes](../../core-api/app/application/services/lotes.py)
- **RD04.** El Builder valida corte y empaque según configuración. El hielo puede ser 0 kg, su cantidad debe ser finita y no negativa y, cuando es positiva, exige tarifa configurada. El MVP registra condiciones del pedido. La supervisión física de la cadena de frío queda fuera de esa validación. [PedidoBuilder](../../core-api/app/domain/patterns/pedido_builder.py)
- **DAS.** El v0.3 APA7 externo es el principal. Las referencias numeradas del repositorio se basan en el v0.1 histórico. Las diferencias de implementación se documentan en AMP-12 y AMP-13. AMP-10 continúa pendiente.
