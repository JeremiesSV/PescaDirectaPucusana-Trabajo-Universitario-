# Decisiones y actualización de diagramas

Revisión contra la tabla 27 y las vistas históricas del DAS v0.1. El documento principal es el DAS v0.3 APA7 externo. Los [diagramas fuente del cierre](../diagramas/README.md) son la referencia para sustituir las vistas históricas. Los diagramas siguientes representan el código de esta entrega y pueden incorporarse a los capítulos IX, X y XI. El PDF original conserva sus vistas impresas.

| ADR | Evidencia actual | Nota de revisión |
|---|---|---|
| 01 · Aplicación web adaptable | React y CSS, pruebas de navegador documentadas en [resultados](pruebas-y-rendimiento.md). | La evidencia de navegador se limita a Chrome. |
| 02 · Core modular multicapa | [Composición](../../core-api/app/composicion.py) y paquetes de dominio, aplicación, infraestructura y presentación. | Añadir reportes y logística a la vista de componentes. |
| 03 · FastAPI | [Core](../../core-api/app/main.py) y [notificaciones](../../notifications/app.py). | OpenAPI del core publicado en desarrollo. |
| 04 · React y TypeScript | [Rutas](../../web/src/App.tsx), componentes reutilizables, TypeScript estricto. | Añadir paneles y reportes. |
| 05 · PostgreSQL | [Migraciones y tablas](migraciones-y-tablas.md). | Separar bases y roles en el diagrama. |
| 06 · Servicio de avisos separado | [Compose](../../compose.yaml). | Incluir el relay y la validación interna. |
| 07 · Mensajería y Outbox | [Relay](../../outbox-relay/main.py), [topología](../../infra/mensajeria/topologia.py) y [consumidor](../../notifications/servicio/mensajes.py). | Incluir confirmaciones, reintentos y cola fallida. |
| 08 · JWT, Argon2id y RBAC | [Seguridad](../../core-api/app/infrastructure/security/gestores.py), [Nginx](../../web/nginx.conf) y [validación interna](../../core-api/app/presentation/controllers/interno.py). | Añadir sesiones revocables y límite HTTP 429. |
| 09 · Bloqueos de inventario | [Pedidos](../../core-api/app/application/services/pedidos.py). | Distinguir compromiso, salida y entrega. |
| 10 · Docker Compose | [Compose local](../../compose.yaml) y [demostración](../../compose.demo.yaml). | Solo Nginx es accesible desde el host por defecto. |
| 11 · Estructuras propias | [Patrones, estructuras y SOLID](patrones-estructuras-y-solid.md). | Explicitar que el costo de reconstrucción difiere de una operación individual. |
| 12 · Grafos y Leaflet | [Grafo](../../core-api/app/domain/structures/grafo_logistico.py) y [mapa](../../web/src/components/ui/MapaRuta.tsx). | Registrar la ratificación de Dijkstra y el recorrido referencial. |
| 13 · Diagramas como código | Mermaid de esta evidencia. | Parcial. Falta integrar estas vistas con el resto de diagramas y recalibrar el PDF en una revisión documental. |
| 14 · REST y eventos versionados | [Topología](../../infra/mensajeria/topologia.py) y [validación interna](../../core-api/app/presentation/controllers/interno.py). | Las bases permanecen aisladas. El acceso acotado del relay sigue el modelo Outbox. |

El registro [de ampliaciones](../ampliaciones-das.md) contiene AMP-01 a AMP-13 y las decisiones de las etapas. La demostración autorizada funciona como proyecto distinto. AMP-10 sigue pendiente de ratificación y los ciclos se documentan con la tabla de turnos existente y la auditoría. 

## C4 · Contexto y contenedores que deben actualizarse

```mermaid
flowchart LR
  P["Pescador"] --> W
  R["Restaurante"] --> W
  A["Administrador"] --> W
  W["Web · React y Nginx"] -->|REST| C["Core API · FastAPI"]
  W -->|REST| N["Notifications · FastAPI"]
  C -->|SQL| PC[("pesca_core")]
  U["Outbox relay"] -->|SQL limitado a Outbox| PC
  U -->|AMQP con confirmación| Q["RabbitMQ"]
  Q -->|AMQP y confirmación del consumidor| N
  N -->|SQL| PN[("pesca_notifications")]
  N -->|REST interno · AMP-07| C
  W -.->|Teselas solicitadas por el navegador| O["OpenStreetMap"]
```

La vista de despliegue debe indicar `127.0.0.1:8080` en desarrollo, el puerto configurable, la red interna y las dos bases de negocio dentro del contenedor PostgreSQL. `pesca_core_test` y las instancias de demostración corresponden a otros proyectos Compose. En producción se requiere HTTPS para los atributos de las cookies.

## UML · Secuencia comercial y eventos

```mermaid
sequenceDiagram
  participant R as Restaurante
  participant A as Administrador
  participant C as Core API
  participant P as PostgreSQL
  participant O as Outbox relay
  participant Q as RabbitMQ
  participant N as Notifications
  R->>C: Enviar pedido con precio acordado
  C->>P: Guardar pedido e historial
  Note over C,P: Confirmar por pescador compromete inventario
  A->>C: Registrar salida
  C->>P: Bloquear pedido e inventario, guardar ruta, movimiento y Outbox
  O->>P: Leer evento pendiente
  O->>Q: Publicar y esperar confirmación
  O->>P: Marcar evento publicado
  Q->>N: Entregar evento
  N->>N: Guardar avisos y marca de procesado en su base
  N-->>Q: Confirmar después del commit
  A->>C: Registrar entrega
  C->>P: Guardar fecha, historial y Outbox
```

## UML · Autenticación y clases que deben revisarse

- **Secuencia de autenticación.** Añadir Nginx y HTTP 429, cookie de refresh rotatoria, sesión persistida, revocación inmediata, renovación única en el cliente y validación interna entre servicios. El navegador conserva el access token en memoria.
- **Clases de dominio y componentes.** Añadir `ServicioReportes`, `RepositorioReportes`, `ReportesSQL`, `FiltrosReporte`, `Reporte` y sus dependencias por capa. En logística, distinguir `GrafoLogistico`, `RutaDistribucion` y `Despacho`. Los reportes utilizan tablas existentes.
- **Entidades y datos.** Revisar la tabla 77 con la lista de migraciones, roles, Outbox e historial técnico de sesiones. La vista de notificaciones debe indicar el registro local de eventos procesados.
