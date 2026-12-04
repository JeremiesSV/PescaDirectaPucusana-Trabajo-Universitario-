# Fuentes de diagramas

Las referencias numéricas identifican figuras del PDF histórico. La sustitución editorial en el DAS v0.3 APA7 se gestiona externamente. Estas vistas son selectivas y se complementan con la [correspondencia UML](../evidencias/correspondencia-uml.md), los [contratos](../evidencias/contratos.md) y las [tablas definitivas](../evidencias/migraciones-y-tablas.md).

| Fuente | Figuras históricas que requieren actualización | Elementos que siguen siendo válidos |
|---|---|---|
| [Clases](clases.puml) | 7, 8A–8C, 9A–9C, 10A–10B, 11A–11B | Entidades de dominio y responsabilidades principales. Los nombres y tipos concretos se ajustan a la matriz. |
| [Autenticación](autenticacion.puml) | 15 | Ingreso y cierre en el core. Incorporar refresh opaco, revocación, HTTP 429 e identidad interna. |
| [Eventos](eventos.mmd) | 18, 24 | Mensajería asíncrona. Añadir Outbox, confirmaciones, deduplicación y reintentos. |
| [Contexto y componentes](componentes.mmd) | 1, 2, 22 y 23 | Tres roles y core multicapa. Precisar proxy, relay y dependencias entre servicios. |
| [Paquetes](paquetes.puml) | 25 | Capas del core. Añadir composición y organización simplificada de notifications. |
| [Persistencia](persistencia.mmd) | 26A–26B y 27 | Entidades de negocio y dos bases separadas. Las flechas continuas indican referencias dentro de una base y las discontinuas, vínculos lógicos. El inventario de columnas prevalece sobre la vista resumida. |
| [Despliegue](despliegue.puml) | 28 y 29 | Docker Compose y separación de servicios. Mostrar el único puerto publicado y las redes. |

Se validó la sintaxis de las cuatro fuentes PlantUML y las tres Mermaid en el [acta de cierre](../evidencias/verificacion-cierre.md).

Las figuras 3–5 conservan los actores y permisos a nivel conceptual. La figura 6 sigue siendo una vista conceptual. Los flujos 12–14, 16–17 y los estados 19–21 deben cotejarse al maquetar con RD03, RD04 y la implementación de estados. Los diagramas históricos de flujo conservan su propósito y actores.
