# Acta de verificación final

**Fecha** · 3 de diciembre de 2026, hora de Lima.  
**Alcance** · Cierre documental del MVP. El DAS v0.3 APA7 es el documento principal externo. El PDF v0.1 del repositorio se consultó en solo lectura para identificar figuras históricas. La auditoría independiente de Claude se registra como antecedente comunicado por el equipo, sin hallazgos P0 dentro de su alcance revisado.

## Resultados por método

| Método | Ejecución y resultado | Alcance |
|---|---|---|
| Pruebas unitarias automatizadas | Incluidas en las **58 aprobadas** de Pytest (9,03 s). | Estructuras, patrones, seguridad y reglas de dominio. La salida de Pytest es el total combinado con pruebas de API. |
| Pruebas automatizadas de API y base | Incluidas en la misma suite de **58 aprobadas**. | PostgreSQL real aislado, migraciones, CRUD, propiedad, concurrencia y reportes. |
| Pruebas automatizadas del frontend | **23 aprobadas** en **9 archivos** de Vitest (11,86 s). | Componentes, flujos y cliente con respuestas simuladas donde corresponde. |
| Análisis estático | TypeScript `tsc --noEmit` terminó con código 0. Ruff pasó en core, pruebas, migraciones, notifications, outbox-relay e infraestructura. | Sintaxis y reglas estáticas, separadas de la ejecución funcional. |
| Integración por guion · flujo comercial | `etapa8.py --verificar` aprobó desde la carga ficticia hasta la entrega y los avisos. | PostgreSQL y RabbitMQ reales. Permisos, ACL, persistencia tras reinicio y HTTP 429 con Retry-After al intento 11. |
| Integración por guion · despacho | `etapa7.py` aprobó el despacho concurrente. | Un solo movimiento. El inventario pasó de 10 kg físicos y 3 comprometidos a 7 kg y 0 comprometidos y permaneció igual al entregar. |
| Integración por guion · mensajería | `etapa6.py` comprobó continuidad con el consumidor detenido, deduplicación, reintentos, cola fallida y recuperación tras detener RabbitMQ. También comprobó revocación inmediata, rutas internas privadas y fallo cerrado de AMP-07. | Prueba sobre el broker y Postgres del proyecto aislado. |
| Inspección documental | Se cotejaron contratos y columnas con código y migraciones. PlantUML `-checkonly` y Mermaid `parse` aprobaron las siete fuentes. | La sintaxis se verificó. La maquetación en el DAS v0.3 se gestiona externamente. |
| Verificación visual | Las cinco [capturas de Etapa 8](capturas.md) y su inspección visual se conservan como evidencia previa. | El cierre se concentró en pruebas automatizadas y revisión documental. |

Las pruebas de integración se ejecutaron en `pesca-cierre-verificacion`, puerto `18090` y volúmenes propios. Se usó el guion de Etapa 8 con el nombre de proyecto, el archivo de entorno y el puerto sustituidos únicamente en memoria. Los guiones de Etapas 6 y 7 se dirigieron al mismo proyecto aislado. Para Etapa 6 se habilitó temporalmente `Zona QA` en ese core. Los volúmenes y credenciales de desarrollo se conservaron. La huella SHA-256 del PDF histórico coincidió antes y después del cierre.

## Muestra adicional de RNF12

200 solicitudes GET autenticadas sobre IPv4 local, 40 por endpoint y cuatro trabajadores. El p95 global fue **70,19 ms**, el máximo **91,09 ms** y **200/200** quedaron por debajo de 2 s. Dataset de demostración con dos lotes y un pedido entregado al medir. El ensayo previo conserva sus propios resultados y la observación de latencia por nombre localhost en Windows. [Medición anterior y metodología](pruebas-y-rendimiento.md)

| Endpoint | p95 (ms) | Máximo (ms) |
|---|---:|---:|
| Catálogo | 51,09 | 54,48 |
| Inventario | 72,01 | 78,88 |
| Ventas | 72,76 | 74,64 |
| Trazabilidad | 73,89 | 91,09 |
| Notificaciones | 62,85 | 64,78 |

RNF11, RNF12, RNF13 y RNF17 mantienen evaluación parcial. Véanse la [matriz individual](matriz-trazabilidad.md) y los [límites de evidencia](riesgos-y-limitaciones.md).
