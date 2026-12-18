# Pesca Directa Pucusana

## Versionado del DAS

El documento principal elegido por Vanguard Core es el **DAS v0.3 APA7**, gestionado externamente. El PDF histórico v0.1 se conserva localmente en `docs/das/` y queda excluido de Git porque su portada contiene datos personales. Los números de figura de este repositorio remiten al PDF histórico. El [registro de ampliaciones](docs/ampliaciones-das.md), las [evidencias de cierre](docs/evidencias/README.md) y los [diagramas fuente](docs/diagramas/README.md) documentan la implementación vigente.

## Etapa 9 · Pagos manuales

En **Pedidos**, abre un pedido entregado. El restaurante propietario puede declarar Yape, Plin, transferencia bancaria o efectivo contra entrega. El pescador que vendió el pedido puede confirmar la recepción. El administrador puede consultar el método, el importe y el estado. El pago es un registro manual y los reportes conservan los importes acordados de pedidos entregados. [AMP-14 y contrato](docs/evidencias/pagos-etapa9.md)

La demostración y la suite de backend usan un proyecto Docker separado, puerto 18094 y credenciales ficticias. Desde la raíz, con Python y Docker activos, ejecuta el siguiente comando.

```powershell
python infra/verificacion/etapa9.py
```

Abre [127.0.0.1:18094](http://127.0.0.1:18094). Usa `admin-demo@example.org`, `pescador-demo@example.org` o `restaurante-demo@example.org`. Consulta `DEMO_CLAVE` en el archivo local `.env.verificacion-etapa9`. El guion deja un pedido entregado con pago confirmado para consultar desde los tres roles.

## Etapas 1 a 8

El bloque 1A incluye la API de autenticación y autorización, PostgreSQL y RabbitMQ. Desde la Etapa 6, `outbox-relay` publica eventos confirmados por RabbitMQ y `notifications` consume y persiste los avisos en su propia base. El bloque 1B incluye el inicio público, registro, inicio de sesión y paneles por rol. Nginx publica únicamente web en 127.0.0.1:8080 por defecto. WEB_PORT permite cambiar el puerto. Los servicios internos permanecen en una red Docker aislada. Solo web se conecta además a la red de entrada necesaria para publicar el puerto en Docker Desktop.

### Arranque local en Windows

Con Docker Desktop en modo de contenedores Linux y desde PowerShell en la raíz del proyecto:

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

Sustituye los valores `CAMBIAR_…` en `.env` por valores propios. Para generar una clave aleatoria localmente, puedes usar PowerShell:

```powershell
$bytes = New-Object byte[] 48
$generador = [Security.Cryptography.RandomNumberGenerator]::Create()
try { $generador.GetBytes($bytes) } finally { $generador.Dispose() }
[Convert]::ToBase64String($bytes)
```

Usa valores diferentes para cada secreto. Conserva `COOKIE_SECURE=false` para desarrollo HTTP local. En producción establece `APP_ENV=production` y `COOKIE_SECURE=true` con HTTPS.

```powershell
docker compose up -d --wait postgres rabbitmq
docker compose build core-api notifications outbox-relay web
docker compose run --rm core-api alembic upgrade head
docker compose run --rm --no-deps notifications alembic upgrade head
docker compose exec -T postgres sh /opt/pdp/provisionar-relay.sh
docker compose up -d --wait
docker compose ps
curl.exe -fsS http://localhost:8080/api/v1/salud
```

Abre [http://localhost:8080](http://localhost:8080) en tu navegador. Si el puerto está ocupado, configura WEB_PORT en tu .env y abre el nuevo puerto.

Para crear al administrador, crea el archivo `.env.admin` y define `ADMIN_INICIAL_CORREO` y `ADMIN_INICIAL_NOMBRE`. La contraseña se solicita de forma interactiva mediante `getpass`.

```powershell
docker compose run --rm --env-from-file .env.admin core-api python -m app.cli crear-admin
```

Como alternativa a la solicitud interactiva, incluye en `.env.admin` `ADMIN_INICIAL_CLAVE` y retírala después de crear la cuenta. Mantén estos valores fuera del control de versiones.

### API a través de Nginx

| Método | Ruta | Operación |
|---|---|---|
| POST | `/api/v1/auth/registro` | Alta de pescador o restaurante con `nombre`, `correo`, `contrasena`, `rol` y `telefono` opcional. |
| POST | `/api/v1/auth/login` | Inicio con `correo` y `contrasena`. Devuelve JWT y cookie `pdp_refresh`. |
| POST | `/api/v1/auth/refresh` | Renueva mediante la cookie y rota el refresh. |
| POST | `/api/v1/auth/logout` | Revoca por JWT o cookie y elimina la cookie. |
| GET | `/api/v1/usuarios/yo` | Consulta de la cuenta autenticada. |
| GET | `/api/v1/administracion/resumen-usuarios` | Conteos reales para el rol administrador. |
| GET | `/api/v1/salud` | Comprueba la conexión a PostgreSQL. |

Las rutas protegidas reciben `Authorization: Bearer <access_token>`. OpenAPI está disponible en desarrollo mediante `/api/v1/docs` y `/api/v1/openapi.json`, a través de Nginx.

### Etapa 2

- **Mi perfil** está disponible para los tres roles. Permite actualizar nombre, correo y teléfono. Cambiar la contraseña requiere la contraseña actual y cierra todas las sesiones de la cuenta.
- **Gestión de usuarios** permite al administrador buscar por nombre o correo, filtrar por rol y estado, y gestionar las cuentas de pescadores y restaurantes. Las cuentas administrativas están protegidas y su alta sigue a cargo del CLI.
- **Embarcaciones** permite a cada pescador registrar y editar las propias. El administrador supervisa todas en modo consulta. La matrícula se guarda normalizada en mayúsculas y es única. El estado inicial es «Registrada». Cuando exista historial de desembarque, el estado se lee del último ciclo.
- **Auditoría** ofrece al administrador una consulta paginada de los cambios persistidos en perfiles, contraseñas, cuentas y embarcaciones. Los registros conservan el responsable, fecha y entidad de la acción.

| Método | Ruta | Operación |
|---|---|---|
| PUT | `/api/v1/usuarios/yo` | Actualizar perfil propio. |
| PUT | `/api/v1/usuarios/yo/contrasena` | Cambiar contraseña y revocar sesiones. |
| GET / PUT | `/api/v1/administracion/usuarios` / `/api/v1/administracion/usuarios/{id}` | Listar cuentas y actualizar estado o rol. |
| GET | `/api/v1/administracion/auditoria` | Consultar auditoría paginada. |
| GET / POST | `/api/v1/embarcaciones` | Consultar o registrar embarcaciones según el rol. |
| PUT | `/api/v1/embarcaciones/{id}` | Editar una embarcación propia. |

Para actualizar un entorno existente, construye las imágenes, ejecuta `alembic upgrade head` y recrea `core-api` y `web`. La migración `0002` agrega las tablas de embarcaciones y auditoría sobre el mismo volumen.

### Etapa 3

- En **Desembarque**, el pescador solicita turnos para sus propias embarcaciones y consulta su posición real, ciclos en atención e historial. El administrador autoriza el atraque al primer turno pendiente y avanza cada ciclo por los estados permitidos.
- PostgreSQL conserva los ciclos. Un bloqueo transaccional compartido y un índice único parcial protegen el orden FIFO y la regla de un ciclo activo por embarcación. La cola enlazada se reconstruye a partir de los pendientes al autorizar un atraque. Sus operaciones individuales son O(1) y su reconstrucción es O(n).
- En **Especies y restricciones**, el administrador registra y edita especies y sus periodos operativos. La vigencia se calcula en `America/Lima` con ambos extremos incluidos. El entorno se instala con el catálogo vacío.
- La revisión aditiva `0003` crea `turnos_desembarque`, `especies` y `restricciones_especie`. El historial conserva un registro por ciclo y las transiciones también quedan en auditoría. AMP-10 sigue pendiente.

| Método | Ruta | Operación |
|---|---|---|
| GET / POST | `/api/v1/turnos-desembarque` | Consultar cola, atención o historial y solicitar turno según el rol. |
| PUT | `/api/v1/turnos-desembarque/{id}/estado` | Avanzar al siguiente estado permitido. |
| GET / POST / PUT | `/api/v1/especies` y `/api/v1/especies/{id}` | Listar, registrar y actualizar especies. |
| GET / POST / PUT | `/api/v1/especies/{id}/restricciones` y `/api/v1/especies/{id}/restricciones/{restriccion_id}` | Consultar, registrar y editar periodos. |

### Etapa 4

- El pescador registra capturas asociadas a un desembarque propio finalizado o despachado. El backend verifica la especie y la restricción vigente, y registra procedencia, peso, precio, inventario y movimiento inicial.
- El catálogo ofrece búsqueda por especie o embarcación, rango de precio y disponibilidad mínima. El árbol AVL se reconstruye en cada consulta desde las ofertas elegibles de PostgreSQL, con clave (precio por kg, UUID). Solo aparecen lotes publicados, con existencias disponibles y especies habilitadas por su estado y vigencia.
- El pescador ajusta el inventario propio. El administrador tiene supervisión de solo lectura. Un ajuste que agota la disponibilidad de un lote publicado lo deja agotado. Tras reponer existencias, el pescador puede volver a publicarlo si sigue habilitado. El retiro conserva movimientos e historial.
- La revisión aditiva `0004` agrega lotes, inventarios, movimientos y registros Outbox. Cada publicación válida guarda `lote.publicado` junto con el estado del lote y su auditoría. Desde la Etapa 6, el relay entrega los eventos pendientes y notifications los consume.

| Método | Ruta | Operación |
|---|---|---|
| GET | `/api/v1/catalogo` | Búsqueda y filtros de ofertas disponibles. |
| GET / POST | `/api/v1/lotes` | Historial de capturas o registro por el pescador. |
| GET | `/api/v1/lotes/especies` | Especies elegibles para registrar capturas. |
| PUT | `/api/v1/lotes/{id}/estado` | Publicar o retirar. |
| POST | `/api/v1/lotes/{id}/ajustes` | Ingresar un ajuste de entrada o salida. |
| GET | `/api/v1/lotes/{id}/movimientos` | Consultar movimientos y existencias según permisos. |

### Etapa 5

El restaurante selecciona lotes de un pescador desde el catálogo, personaliza cantidades, corte, empaque y hielo, y guarda el pedido como borrador. Puede recuperar, editar, deshacer o eliminar borradores. El resumen en soles se calcula en el servidor. Al enviar se fijan los precios unitarios, los servicios y el flete.

El pescador acepta, rechaza o inicia la preparación de los pedidos que recibe. El comprador puede cancelar antes del despacho en los estados permitidos. El administrador consulta el historial de todos los pedidos.

La confirmación bloquea las filas de los lotes e inventarios en orden determinista, revalida las existencias y aumenta la cantidad comprometida. La cancelación libera los compromisos cuando existen. Se guardan los movimientos, el historial, la auditoría y los eventos Outbox con la misma transacción. Desde la Etapa 7, el despacho descuenta la cantidad física y libera el compromiso en la misma transacción.

#### Configurar flete y servicios

Usa `PEDIDOS_PARAMETROS` en `.env` para cargar parámetros referenciales autorizados por tu equipo. Esta es una **muestra de formato con valores ficticios**, sin valor comercial oficial. Las distancias se configuran en kilómetros y los importes en soles. Los precios de corte y empaque se aplican por línea. El de hielo se aplica por kilogramo. Coloca el JSON en una sola línea.

```dotenv
PEDIDOS_PARAMETROS='{"zonas":{"Zona de prueba":{"estrategia":"distancia_peso","distancia_km":"2.5","base":"5","por_km":"2","por_kg":"0.50"}},"corte":{"Sin corte":"0","Filete":"2.00"},"empaque":{"Estándar":"0","Caja":"1.50"},"hielo":"1.10"}'
```

La estrategia `fijo` usa el importe base. `distancia_peso` suma base, distancia por tarifa kilométrica y peso total por tarifa por kilogramo. El peso incluye el hielo. Con la configuración vacía, los usuarios pueden guardar borradores. El envío requiere una zona configurada y una estimación disponible. Después de editar el entorno, actualiza la API:

```powershell
docker compose up -d --wait --no-deps core-api
```

| Método | Ruta | Operación |
|---|---|---|
| GET / POST | `/api/v1/pedidos` | Consultar según el rol o guardar un borrador como comprador. |
| GET / DELETE | `/api/v1/pedidos/{id}` | Consultar el detalle o eliminar un borrador propio. |
| GET | `/api/v1/pedidos/opciones` | Obtener las zonas y opciones de personalización del entorno. |
| PUT | `/api/v1/pedidos/{id}/borrador` | Guardar cambios. |
| POST | `/api/v1/pedidos/{id}/deshacer` | Recuperar la versión anterior. |
| PUT | `/api/v1/pedidos/{id}/estado` | Cambiar el estado según actor y reglas de transición. |

La revisión `0005` agrega los pedidos, detalles, cambios de borrador, historial y destinos referenciales, y vincula los movimientos de inventario al pedido correspondiente. La entrega de eventos se incorporó en la Etapa 6. El despacho y la entrega se registran desde la Etapa 7.

### Etapa 6

La campana muestra el contador de avisos sin leer. Los restaurantes gestionan suscripciones por especie desde el catálogo. Las nuevas ofertas se distribuyen entre quienes tienen una suscripción activa al procesar el evento. El envío y la cancelación de un pedido avisan al pescador. La confirmación, el rechazo y la preparación avisan al comprador.

El relay declara una cola durable aunque el consumidor esté detenido. Publica mensajes persistentes con confirmación de RabbitMQ y marca el Outbox solo al recibirla. Ante fallos conserva el evento pendiente y aplica espera creciente. Notifications registra el identificador procesado y los avisos en una sola transacción, confirma después del commit y conserva fallos permanentes en `pdp.notificaciones.fallidos`. Los reintentos transitorios se difieren 1, 5 y 15 segundos.

Todas las operaciones protegidas de notificaciones consultan a `core-api` mediante AMP-07. Si la autoridad de sesiones está indisponible, responden 503. Las operaciones comerciales siguen usando su propia base y Outbox durante esas interrupciones. Nginx bloquea la interfaz interna. Notifications accede únicamente a `pesca_notifications`.

#### Actualizar un volumen Docker existente

Configura `RELAY_DB_USER`, `RELAY_DB_PASSWORD` e `INTERNAL_AUTH_SECRET` en `.env` si faltan. Usa claves nuevas, distintas y con al menos 32 bytes. Conserva las credenciales existentes. El comando de aprovisionamiento añade permisos al rol de Outbox en el volumen existente.

```powershell
docker compose up -d --wait postgres rabbitmq
docker compose build core-api notifications outbox-relay web
docker compose run --rm --no-deps core-api alembic upgrade head
docker compose run --rm --no-deps notifications alembic upgrade head
docker compose exec -T postgres sh /opt/pdp/provisionar-relay.sh
docker compose up -d --wait
curl.exe -fsS http://localhost:8080/api/notificaciones/v1/salud
```

| Método | Ruta bajo `/api/notificaciones/v1` | Operación |
|---|---|---|
| GET | `/especies` | Especies activas y estado de suscripción propio. |
| GET | `/suscripciones` | Suscripciones activas del restaurante. |
| PUT / DELETE | `/suscripciones/{especie}` | Suscribirse o cancelar una suscripción propia. |
| GET | `/notificaciones` | Listar avisos propios y filtrar por lectura. |
| GET | `/notificaciones/contador` | Contar los avisos propios sin leer. |
| PUT | `/notificaciones/{id}/lectura` | Marcar como leído un aviso propio. |

La prueba `infra/verificacion/etapa6.py` requiere el proyecto independiente `pesca-etapa6-verificacion`, un archivo `.env.verificacion-etapa6` con credenciales de prueba, puerto 18086, una cuenta administrativa aislada y la zona referencial `Zona QA` con opciones `Entero` y `Caja`. El guion detiene y recupera procesos del proyecto aislado, comprueba la DLQ y genera sus propios datos de prueba.

### Etapa 7

En **Logística** el administrador registra y edita nodos con coordenadas, administra conexiones bidireccionales y abre las vistas de pedidos en preparación y en tránsito. En el detalle del pedido puede confirmar el despacho y la entrega. El comprador y el pescador consultan sus recorridos y fechas desde **Pedidos**.

La revisión `0006` añade aristas, rutas y despachos de la tabla 77. Agrega puntos y enlaces de referencia desde el DPA a Lima Sur y Lima Centro. El grafo reconstruido desde PostgreSQL admite BFS y DFS y utiliza Dijkstra con distancias no negativas para seleccionar el camino más corto desde Pucusana a un nodo alcanzable de la zona. La dirección ingresada sigue siendo una referencia comercial. El recorrido termina en un punto referencial de la zona.

**Tarifas estimadas de demostración.** `.env.example` incluye `PEDIDOS_PARAMETROS` para Lima Sur y Lima Centro. Con la red inicial, la distancia es 38 km y 62 km respectivamente. La estimación suma una base de S/ 12 o S/ 15, S/ 0,75 por km y S/ 0,25 por kg incluyendo el hielo. Se cobra el corte o empaque según la opción y el hielo por kg. Las opciones y los importes se pueden configurar. Una zona con nodos y sin camino disponible impide enviar un pedido nuevo para esa zona. Las configuraciones antiguas sin nodos conservan la estimación por distancia configurada hasta que se agregue su red. El despacho exige una ruta y conserva los importes congelados al enviar el pedido, aunque haya cambiado el recorrido.

La salida inmoviliza una copia del recorrido y registra el descuento físico, la liberación del compromiso, el movimiento, el historial, la auditoría y el Outbox en una sola transacción. **Entregar** registra la fecha y conserva el inventario. El comprador y el pescador reciben un aviso de cada cambio logístico. Después de despachar se bloquea la cancelación.

El listado de paradas y la distancia se calculan localmente. El mapa Leaflet usa teselas de OpenStreetMap con atribución y puede mostrar el trazado aunque el mapa base no cargue. Es una vista referencial sin navegación GPS. [Guía de Leaflet](https://leafletjs.com/examples/quick-start/) · [Política de teselas de OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/)

Para actualizar un entorno que ya ejecuta la Etapa 6, agrega a `.env` la línea de `PEDIDOS_PARAMETROS` de `.env.example` si falta. Ejecuta los siguientes comandos desde la raíz.

```powershell
docker compose build core-api notifications web
docker compose run --rm --no-deps core-api alembic upgrade head
docker compose up -d --wait
curl.exe -fsS http://localhost:8080/api/v1/salud
```

La prueba `infra/verificacion/etapa7.py` solo funciona en el proyecto aislado `pesca-etapa7-verificacion` con `.env.verificacion-etapa7`, puerto 18087, la configuración demostrativa de `.env.example` y un administrador aislado identificado por `ADMIN_INICIAL_CORREO` y `ADMIN_INICIAL_CLAVE`. Registra sus propios datos de demostración y cubre la secuencia desde el desembarque hasta la entrega. Usa volúmenes separados del entorno local.

Verificación de la Etapa 7. Pasaron 57 pruebas Pytest y 22 de Vitest, la compilación de TypeScript y Ruff. El flujo aislado confirmó el despacho concurrente, los cambios de inventario, la conservación del flete y los avisos únicos en RabbitMQ. Chrome con un ancho de 390 px confirmó el trazado y las paradas con las teselas bloqueadas.

<details>
<summary>Archivos creados o actualizados en la Etapa 7</summary>

```text
core-api/app/application/services/logistica.py
core-api/app/application/services/lotes.py
core-api/app/application/services/pedidos.py
core-api/app/composicion.py
core-api/app/domain/entities/logistica.py
core-api/app/domain/entities/lotes.py
core-api/app/domain/interfaces/auth.py
core-api/app/domain/interfaces/logistica.py
core-api/app/domain/patterns/estrategia_flete.py
core-api/app/domain/patterns/pedido_builder.py
core-api/app/domain/structures/grafo_logistico.py
core-api/app/infrastructure/database/modelos_logistica.py
core-api/app/infrastructure/repositories/auth.py
core-api/app/infrastructure/repositories/logistica.py
core-api/app/main.py
core-api/app/presentation/controllers/logistica.py
core-api/app/presentation/controllers/pedidos.py
core-api/migrations/versions/0006_logistica.py
core-api/tests/test_logistica.py
core-api/tests/test_migraciones.py
infra/verificacion/etapa7.py
notifications/servicio/mensajes.py
web/src/App.tsx
web/src/app/modulos.ts
web/src/components/ui/MapaRuta.tsx
web/src/components/ui/SeguimientoPedido.tsx
web/src/estilos.css
web/src/features/gestion/FormulariosLogistica.tsx
web/src/lib/api/logistica.ts
web/src/lib/api/lotes.ts
web/src/pages/Inicio.tsx
web/src/pages/Logistica.tsx
web/src/pages/Lotes.tsx
web/src/pages/Pedidos.tsx
web/src/test/logistica.test.tsx
web/nginx.conf
web/package.json
web/package-lock.json
.env.example
.env
AGENTS.md
README.md
docs/ampliaciones-das.md
```

</details>

### Etapa 8

**Reportes y trazabilidad** reúne capturas, existencias, pedidos y entregas según el rol. El administrador tiene alcance general y auditoría, el pescador consulta sus capturas y ventas y el restaurante consulta sus pedidos y compras. Las cifras proceden de PostgreSQL. Los intervalos se interpretan en la zona horaria de Lima, con ambas fechas incluidas. Inventario muestra existencias actuales de lotes registrados en el periodo y ventas muestra importes acordados de pedidos entregados.

#### Demostración aislada en Windows

Con Docker Desktop activo y Python 3.12 o posterior, ejecuta desde la raíz.

```powershell
python infra/verificacion/etapa8.py
```

Abre [127.0.0.1:18088](http://127.0.0.1:18088). Usa `admin-demo@example.org`, `pescador-demo@example.org` o `restaurante-demo@example.org`. En VS Code abre el archivo local `.env.demostracion` y consulta la línea `DEMO_CLAVE`. Esa clave aleatoria corresponde únicamente a las cuentas ficticias. La demostración usa volúmenes y credenciales propios y la interfaz muestra «Datos de demostración». El entorno de desarrollo sigue en [localhost:8080](http://localhost:8080).

- **Administrador** · consulta **Reportes y trazabilidad**, abre una captura y revisa su auditoría o entra a **Logística**.
- **Pescador** · consulta sus capturas, inventario y ventas entregadas.
- **Restaurante** · consulta **Compras entregadas**, abre la trazabilidad y revisa sus notificaciones.

Para repetir Pytest, los controles de permisos y persistencia, el flujo comercial y la medición HTTP en un proyecto distinto, ejecuta `python infra/verificacion/etapa8.py --verificar`. Consulta el [índice de evidencias para el DAS](docs/evidencias/README.md).

### Pruebas y migraciones

Ejecuta Vitest y la compilación estricta de TypeScript en el contenedor de construcción:

```powershell
docker build --target build -t pesca-web-pruebas ./web
docker run --rm --network none pesca-web-pruebas npm test
```

Para integración, configura `CREATE_TEST_DB=true` y una contraseña propia en `TEST_DB_PASSWORD` **antes** de inicializar PostgreSQL. Usa un proyecto Compose de pruebas con volumen propio si ya tienes un volumen de desarrollo.

```powershell
docker compose -p pesca-1a-pruebas up -d --wait postgres
docker compose -p pesca-1a-pruebas -f compose.yaml -f compose.test.yaml run --rm --build core-api pytest
docker compose run --rm --no-deps core-api ruff check --no-cache .
docker compose run --rm --no-deps core-api ruff format --check --no-cache .
```

La suite verifica la ejecución de `downgrade` y `upgrade` en la base aislada. El script `infra/postgres/init/01-crear-bases.sh` se ejecuta únicamente al inicializar un volumen vacío. **`docker compose down -v` destruye los datos del proyecto Compose seleccionado.** Para conservar los datos, usa un proyecto separado con un volumen nuevo. Si Windows cambia los finales de línea, vuelve a guardar el script como LF.

El inicio de sesión usa una cuota por IP de 10 solicitudes por minuto en Nginx. Al excederla, responde HTTP 429 con `Retry-After`.
