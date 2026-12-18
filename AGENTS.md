# AGENTS.md — Pesca Directa Pucusana

> Instrucciones normativas para agentes de implementación (OpenAI Codex en VS Code).
> Versión del archivo 1.2 · 03/12/2026 · Documento principal DAS v0.3 APA7, gestionado externamente. El PDF de `docs/das/` es el DAS v0.1 histórico.

---

## 0. Cómo leer y usar este archivo

### 0.1 Reparto de roles

| Herramienta | Rol | Qué puede hacer | Qué NO puede hacer |
|---|---|---|---|
| **Codex (tú)** | Implementación principal | Escribir código, pruebas, migraciones y documentación técnica dentro del alcance de la etapa en curso | Cambiar decisiones arquitectónicas, ampliar el alcance de la etapa, aprobar sus propios cambios |
| **ChatGPT** | Coordinación arquitectónica y documental | Definir etapas, redactar ADR y ampliaciones del DAS | — |
| **Claude** | Revisor técnico independiente | Auditar código, seguridad, trazabilidad y cumplimiento de este archivo | — |
| **Usuario (equipo Vanguard Core)** | Autoridad final | Ratificar ampliaciones y resolver inconsistencias | — |

### 0.2 Jerarquía de autoridad (de mayor a menor)

1. **Decisiones y ampliaciones ratificadas por el equipo**, registradas en la sección 17 y en `docs/ampliaciones-das.md`; prevalecen únicamente sobre las partes del DAS que modifican expresamente.
2. **DAS v0.3 APA7 principal, gestionado externamente** (requerimientos RF/RNF, reglas RD, casos de uso CU, ADR01–ADR14, diagramas).
3. **Este AGENTS.md.**
4. Instrucciones puntuales del usuario en la tarea en curso.

Si existe una contradicción no resuelta por una ampliación aprobada, detente solo en la parte afectada y repórtala (sección 18.3). No elijas en silencio. Los diagramas de autenticación y despliegue anteriores a las correcciones se actualizarán después de verificar el código; no constituyen un bloqueo para la Etapa 1.

### 0.3 Limitación de la fuente

El PDF histórico contiene diagramas como imágenes y no desarrolla los capítulos V a XI. La referencia vigente del equipo es la versión externa v0.3 APA7. Este archivo transcribe lo necesario para la etapa en curso. **Antes de implementar un módulo cuyos detalles no estén aquí, NO inventes**: consulta `docs/das/`, y si el detalle falta, repórtalo como vacío (sección 18.3).

### 0.4 Estados de decisión usados en este archivo

| Marca | Significado |
|---|---|
| ✅ **APROBADO** | Decisión del DAS o ampliación aprobada por el usuario. Obligatoria. |
| 🟡 **PROPUESTO** | Propuesta pendiente de ratificación. **No implementar** hasta que figure como aprobada. |
| ⏳ **PENDIENTE** | Funcionalidad no implementada. Nunca debe presentarse como disponible. |
| 🔶 **A CONFIRMAR** | Interpretación derivada del DAS que debe confirmarse en la etapa que la implementa. |

---

## 1. Proyecto y alcance

**Pesca Directa Pucusana** es una plataforma web B2B (proyecto universitario de Arquitectura de Software, Escuela Profesional de Ingeniería de Software, Universidad Autónoma del Perú) para la comercialización directa, gestión operativa del desembarque, logística y trazabilidad de productos pesqueros artesanales del Desembarcadero Pesquero Artesanal (DPA) de Pucusana.

- **Actores (3):** Pescador artesanal (ACT01), Restaurante o cevichería (ACT02), Administrador (ACT03; absorbe supervisión operativa y coordinación logística).
- **Equipo:** Vanguard Core, Grupo 2.
- **Metodología:** RUP, desarrollo iterativo e incremental.
- **Sin transacciones monetarias reales** (RS08). Sin dependencia de sistemas gubernamentales (RS09). Sin app móvil nativa (RS13): acceso móvil mediante web responsive.

---

## 2. Estado actual del proyecto

### 2.1 Etapa en curso: **Etapa 9 — Registro manual de pagos (AMP-14)**

| Bloque | Contenido | Estado |
|---|---|---|
| **1A** | Docker Compose, creación de bases, FastAPI, migración 0001, autenticación, RBAC, pruebas Pytest | ✅ Verificado |
| **1B** | Frontend: identidad visual, inicio público, login, registro, layout y tres paneles base, pruebas Vitest | ✅ Verificado |
| **1C** | Guía de ejecución en Windows y lista de comprobación de aceptación | ⏳ PENDIENTE |

### 2.2 Hoja de ruta indicativa (Etapas 1 a 9)

| Etapa | Alcance | RF / CU principales |
|---|---|---|
| 1 | Configuración, registro, login, RBAC, paneles base | RF08, RF09, RF10 (parcial), RF23 (parcial) · CU10, CU11 |
| 2 | Perfil, administración de usuarios, auditoría, embarcaciones | RF10, RF11 · CU12, CU13, CU25 |
| 3 | Turnos de desembarque (FIFO), estados operativos, especies y vedas | RF02, RF12, RF19 · CU01, CU03, CU14 |
| 4 | Lotes, inventario, catálogo, índice AVL, trazabilidad inicial y registro transaccional de eventos Outbox | RF01, RF06, RF07, RF13, RF14 · CU02, CU08, CU15, CU24 |
| 5 | Pedidos (Builder, State, borradores LIFO), confirmación transaccional, flete referencial por zona antes del envío y reutilización de Outbox | RF04, RF15–RF17 · CU06, CU16–CU18 |
| 6 | Notificaciones, suscripciones, outbox-relay, RabbitMQ, validación interna de sesiones | RF03, RF22 · CU04, CU05 |
| 7 | Logística: completar tarifas (Strategy), grafos, rutas, Leaflet y despachos | RF05, RF18, RF21 · CU07, CU19, CU20 |
| 8 | Reportes, trazabilidad completa, panel administrativo completo, endurecimiento, pruebas de rendimiento | RF20, RF23, RF24 · CU09, CU21–CU23 |
| 9 | Declarar y confirmar manualmente el pago de pedidos entregados | AMP-14 |

### 2.3 Estado de los servicios

| Servicio | Estado al cierre de la Etapa 8 |
|---|---|
| `web` | Campana, suscripciones, panel logístico y seguimiento de pedidos con mapa. |
| `core-api` | Operaciones comerciales, rutas, despachos y validación interna de sesiones según AMP-07. |
| `postgres` | Bases independientes `pesca_core` y `pesca_notifications`, con rol limitado para el relay. |
| `rabbitmq` | Intercambio y colas durables para entrega, reintentos y mensajes fallidos. |
| `notifications` | Suscripciones, avisos propios, lectura y consumo idempotente. |
| `outbox-relay` | Publicación confirmada y recuperación de eventos pendientes. |

Un servicio pendiente **debe identificarse expresamente como pendiente** en su `/salud`, su log y el README. Prohibido simular que funciona.

---

## 3. Arquitectura (obligatoria)

### 3.1 Estilo

Arquitectura **híbrida** (ADR02, ADR06): API principal **modular multicapa** + **un** servicio independiente de notificaciones. **No** convertir todos los módulos en microservicios. Estilos combinados: cliente-servidor, multicapa, basada en componentes, orientada a eventos (RabbitMQ + Transactional Outbox).

### 3.2 Unidades desplegables (6 servicios, Docker Compose)

| Servicio | Responsabilidad | Puerto interno | Acceso |
|---|---|---|---|
| `web` | React compilado + Nginx (proxy inverso) | 80 | **Único punto de entrada**; en host: `WEB_PORT` (def. 8080), enlazado a 127.0.0.1 por defecto; acceso LAN explícito solo en red autorizada |
| `core-api` | Operaciones del negocio (FastAPI) | 8000 | Red interna |
| `notifications` | Suscripciones, notificaciones, consumo de eventos | 8000 | Red interna |
| `outbox-relay` | Publica eventos pendientes de `registros_outbox` | — | Red interna |
| `rabbitmq` | Mensajería AMQP | 5672 | Red interna |
| `postgres` | PostgreSQL | 5432 | Red interna |

**Regla:** no publicar puertos al host salvo `web`. Para depuración puede existir `compose.dev.yaml` que enlace **solo a 127.0.0.1** (p. ej. panel de RabbitMQ). Credenciales y secretos solo por variables de entorno (sección 12).

### 3.3 Bases de datos (✅ ADR14)

- `pesca_core`: usuarios, embarcaciones, turnos, especies, lotes, inventarios, pedidos, logística, trazabilidad, auditoría, outbox.
- `pesca_notifications`: suscripciones, notificaciones, eventos procesados.
- **Cada servicio con su propio rol de base de datos y permisos mínimos.** El relay usa un rol distinto del core, con SELECT sobre cuatro columnas de Outbox y UPDATE sobre `publicado` e `intentos` en `pesca_core`. Prohibidas claves foráneas entre bases y prohibido que un servicio consulte la base de otro. Las referencias entre servicios son **lógicas** (UUID) y se resuelven por contratos REST/eventos.

### 3.4 Interfaces entre componentes (Tabla 75 del DAS)

Navegador→web: HTTP · web→core-api: REST/JSON · web→notifications: REST/JSON · core-api→pesca_core: SQL · outbox-relay→pesca_core: consulta/actualización del outbox · outbox-relay→RabbitMQ: AMQP · RabbitMQ→notifications: AMQP · notifications→pesca_notifications: SQL · notifications→core-api: REST interno de validación de sesiones (Etapa 6, AMP-07).

### 3.5 Rutas del proxy Nginx (✅ AMP-03)

| Prefijo público | Destino |
|---|---|
| `/api/v1/` | `core-api:8000` |
| `/api/notificaciones/v1/` | `notifications:8000` |
| `/` | Archivos estáticos de React con *fallback* a `index.html` (SPA) |

### 3.6 Capas de `core-api` (Figura 25 del DAS)

Las dependencias **solo apuntan hacia el dominio**. Las entidades del dominio **no importan** FastAPI, SQLAlchemy, Pydantic, psycopg ni aio-pika.

```
core-api/app/
├── presentation/     # Capa de presentación
│   ├── controllers/  #   routers FastAPI (delgados: validan, delegan, responden)
│   └── schemas/      #   modelos Pydantic de petición/respuesta
├── application/      # Capa de aplicación
│   ├── services/     #   ServicioUsuarios, ServicioAutenticacion, ...
│   └── use_cases/    #   orquestación de casos de uso (CU) cuando aplique
├── domain/           # Capa de dominio (Python puro)
│   ├── entities/     #   Usuario, RolUsuario, ...
│   ├── interfaces/   #   contratos abstractos (RepositorioUsuario, ...)
│   ├── patterns/     #   Factory Method, Builder, Strategy, State ...
│   └── structures/   #   ColaTurnosFIFO, pila LIFO, AVL, grafo ...
├── infrastructure/   # Capa de infraestructura
│   ├── database/     #   engine, sesión, modelos SQLAlchemy (ORM)
│   ├── repositories/ #   implementaciones de las interfaces del dominio
│   ├── security/     #   GestorContrasenas, GestorJWT
│   └── events/       #   registro en outbox (⏳ desde Etapa 4)
├── config.py         # pydantic-settings
├── cli.py            # comandos administrativos
└── main.py           # punto de entrada FastAPI
```

Reglas: los **modelos ORM viven en `infrastructure/database`** y se traducen a entidades de dominio en los repositorios. Los controladores **no contienen reglas de negocio**. Los servicios reciben sus dependencias por **inyección** (interfaces del dominio), nunca instancian infraestructura directamente (SOLID: DIP).

`notifications/app.py` expone la API y contiene SQL de suscripciones y avisos. `notifications/servicio/` agrupa conexión, identidad y consumo AMQP según AMP-13. Véanse los [contratos](docs/evidencias/contratos.md). `outbox-relay/` ejecuta el publicador independiente.

---

## 4. Stack tecnológico (✅ obligatorio, sin sustituciones)

| Capa | Tecnología |
|---|---|
| Frontend | React, TypeScript (modo `strict`), Vite, Tailwind CSS |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2 |
| Base de datos | PostgreSQL |
| Mensajería | RabbitMQ + Transactional Outbox |
| Seguridad | JWT, Argon2id, RBAC |
| Mapas | Leaflet + OpenStreetMap (Etapa 7) |
| Infraestructura | Docker, Docker Compose, Nginx |
| Pruebas | Pytest (backend), Vitest (frontend) |
| Control de versiones | Git, GitHub |

**Bibliotecas permitidas de apoyo** (sin necesidad de ADR): `psycopg` (v3), `pydantic-settings`, `argon2-cffi`, `PyJWT`, `email-validator`, `uvicorn`, `httpx`, `pytest-cov`, `ruff` (backend); `react-router-dom`, `lucide-react`, `react-hook-form`, `zod`, `sonner` (avisos), `@radix-ui/*` (diálogos accesibles), `@fontsource-variable/inter`, `@testing-library/*`, `jsdom` (frontend).

Cambios de tecnología (otro ORM, otro framework, otro broker, Redis, servicios SaaS, etc.) **requieren ADR aprobado antes**; dependencias auxiliares compatibles y justificadas no requieren un ADR propio (sección 18.2).

**Reglas de dependencias:**
- Versiones **fijadas exactamente** (`requirements.txt` con `==`; `package-lock.json` versionado). Imágenes Docker con etiqueta explícita, nunca `latest`.
- Preferir versiones estables, compatibles y mantenidas. Verificar que la versión existe antes de fijarla; no inventar números de versión.
- Para JWT se usa `PyJWT`; prohibido `python-jose`. Prohibido `passlib`/bcrypt para contraseñas (la decisión es Argon2id).
- Sin servicios de pago obligatorios (RS07). Sin CDN externos para fuentes, scripts o estilos (todo autoalojado, salvo teselas de OpenStreetMap en Etapa 7).

---

## 5. Convenciones de código

### 5.1 General

- Idioma: **dominio y UI en español**; comentarios y docstrings en español. Nombres de clases, métodos y atributos del DAS se respetan **literalmente** (`ServicioAutenticacion.iniciar_sesion`, `GestorJWT.emitir_token`, `Usuario.tiene_rol`…). Los paquetes técnicos (`controllers`, `schemas`, `repositories`…) permanecen en inglés como en la Figura 25.
- Sin código muerto, sin `TODO` sin referencia a etapa (`# TODO(Etapa 5): ...`).
- Cada archivo nuevo se crea con ruta exacta documentada en el reporte (sección 18.4).
- **Finales de línea LF** (Windows): el repositorio incluye `.gitattributes` con `* text=auto eol=lf` y `*.sh text eol=lf`. Los scripts `.sh` con CRLF rompen los contenedores.

### 5.2 Python

- Type hints completos; `ruff` (lint + formato) sin errores. Estilo PEP 8, `snake_case`; clases `PascalCase`.
- Visibilidad UML en Python: `_interno`, `__privado` (DAS 4.2.3.2).
- Entidades de dominio como `dataclass` (sin dependencias de framework).
- Excepciones de dominio propias (`ErrorDominio` y derivadas) traducidas a HTTP **solo** en `presentation`.
- Prohibido SQL concatenado: usar parámetros/ORM. Sesiones de BD solo por dependencia inyectada.
- Dinero y cantidades: `Decimal`, **nunca `float`**.

### 5.3 TypeScript / React

- `strict: true`; prohibido `any` sin comentario justificando.
- Componentes funcionales con hooks. Un componente reutilizable por archivo en `components/ui/`.
- Estado de servidor y llamadas HTTP encapsulados en `src/lib/api/`; las páginas no usan `fetch` directamente.
- Formularios con `react-hook-form` + `zod`; mensajes de validación en español.
- Rutas protegidas por rol con un único guardián reutilizable (`RutaProtegida`).

### 5.4 Git

- Ramas: `main` (estable), `etapa-N/<bloque>-<tema>`. Commits al estilo *Conventional Commits* en español (`feat(auth): ...`, `fix:`, `test:`, `docs:`, `chore:`).
- **Nunca** commitear `.env`, claves, volcados de base de datos ni `node_modules`/`.venv`.
- Un commit por unidad lógica; el reporte final de la tarea lista los commits.

### 5.5 API REST

- Prefijo versionado **`/api/v1`**. Rutas en español, `kebab-case`, recursos en plural cuando corresponda.
- JSON con `snake_case`. Fechas en **ISO 8601 UTC**; el frontend las convierte a `America/Lima`.
- UUID como identificador de todos los recursos (RD05).
- Formato de error unificado (siempre en español):
  ```json
  {"codigo": "CORREO_DUPLICADO", "mensaje": "Ya existe una cuenta con ese correo.", "detalles": [{"campo": "correo", "mensaje": "..."}]}
  ```
- Códigos HTTP: 200/201/204 éxito · 400 solicitud inválida · 401 no autenticado/credenciales · 403 sin permiso o cuenta deshabilitada · 404 inexistente (o **no propio**, para no revelar existencia) · 409 conflicto · 422 validación · 429 límite temporal de acceso · 500 sin detalles internos.
- Paginación: `?pagina=1&tamano=20` → `{"items": [...], "total": N, "pagina": 1, "tamano": 20}`. Tamaño máximo 100.
- OpenAPI generado por FastAPI en español (títulos, descripciones, tags). Documentación en `/api/v1/docs` **solo en entornos no productivos** (`APP_ENV != production`).

### 5.6 Observabilidad (RNF18)

- Logs estructurados (JSON) con `correlacion_id` por solicitud (cabecera `X-Correlacion-Id`, generado si falta).
- **Prohibido registrar** contraseñas, hashes, tokens, cookies o cuerpos de autenticación.
- `GET /api/v1/salud` → `{"estado": "ok", "servicio": "core-api", "version": "...", "dependencias": {"postgres": "ok"}}` (503 si la BD no responde).

---

## 6. Modelo de datos

### 6.1 Reglas físicas (Tabla 76 del DAS)

| Elemento | Tipo |
|---|---|
| Identificadores | `UUID` (PK) |
| Nombres / descripciones | `VARCHAR` / `TEXT` |
| Cantidades y pesos | `NUMERIC(12,3)` |
| Precios e importes | `NUMERIC(12,2)` |
| Fechas de operación | `TIMESTAMPTZ` (UTC) |
| Periodos de restricción | `DATE` |
| Indicadores | `BOOLEAN` |
| Estados | `VARCHAR` con `CHECK` |
| Datos de eventos | `JSONB` |
| Búsqueda | índices B-tree de PostgreSQL |

Siempre: `PRIMARY KEY`, `FOREIGN KEY` (solo dentro de la misma base), `UNIQUE`, `CHECK`, `NOT NULL` según corresponda. Los índices B-tree **complementan** (no sustituyen) las estructuras académicas (AVL, colas, pilas, grafos).

### 6.2 Tablas de la Etapa 1 (`pesca_core`, migración `0001`)

**`usuarios`** (diccionario del DAS + ✅ AMP-02):

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | UUID | PK, generado por la aplicación |
| `nombre` | VARCHAR(120) | NOT NULL |
| `correo` | VARCHAR(254) | NOT NULL, UNIQUE, almacenado en **minúsculas** |
| `password_hash` | VARCHAR | NOT NULL (hash Argon2id completo) |
| `rol` | VARCHAR(20) | NOT NULL, CHECK ∈ {`PESCADOR`,`RESTAURANTE`,`ADMINISTRADOR`} |
| `activo` | BOOLEAN | NOT NULL, defecto `true` |
| `telefono` | VARCHAR(20) | NULL (AMP-02) |
| `fecha_creacion` | TIMESTAMPTZ | NOT NULL, defecto `now()` (AMP-02) |
| `fecha_actualizacion` | TIMESTAMPTZ | NOT NULL, defecto `now()` (AMP-02) |

**`sesiones`** (✅ AMP-01; soporta CU11 «revoca las credenciales renovables»):

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | UUID | PK; es el **`sid`** que viaja en el access token |
| `usuario_id` | UUID | NOT NULL, FK → `usuarios(id)` |
| `refresh_token_hash` | CHAR(64) | NOT NULL, UNIQUE (SHA-256 del refresh token opaco; **nunca** el token) |
| `fecha_creacion` | TIMESTAMPTZ | NOT NULL |
| `fecha_expiracion` | TIMESTAMPTZ | NOT NULL |
| `fecha_revocacion` | TIMESTAMPTZ | NULL |
| `motivo_revocacion` | VARCHAR(40) | NULL (`CIERRE_SESION`, `ROTACION_REUTILIZADA`, `CUENTA_DESACTIVADA`, `CAMBIO_ROL`, `ADMIN`) |
| `agente_usuario` | VARCHAR(255) | NULL |
| `refresh_hashes_usados` | JSONB | NOT NULL, defecto `[]`, CHECK de tipo array; guarda hashes SHA-256 rotados según AMP-11 |

Índices: `sesiones(usuario_id)`, `sesiones(fecha_expiracion)`. AMP-11 (aprobada): campo `refresh_hashes_usados` JSONB NOT NULL con lista vacía inicial, que conserva exclusivamente hashes de refresh tokens rotados hasta el vencimiento absoluto de la sesión. La migración 0001 ya incorpora la columna y la restricción. Véase el [diccionario definitivo](docs/evidencias/migraciones-y-tablas.md#diccionario-de-sesiones).

### 6.3 Restricciones de integridad del DAS (4.5.4) — a aplicar en su etapa

Unicidad de correo y matrícula · un inventario por lote · **un único turno activo por embarcación** · cantidades físicas/comprometidas ≥ 0 y comprometidas ≤ físicas · precios y cantidades > 0 · unicidad de suscripción (usuario, especie) · unicidad de notificación (usuario, evento) · identificadores únicos de eventos publicados y procesados · conservación del historial.

### 6.4 Migraciones (Alembic)

- Numeración `NNNN_descripcion.py` (`0001_usuarios_y_sesiones.py`). Cada migración con `upgrade()` **y** `downgrade()`.
- **Prohibido editar una migración ya aplicada/commiteada**: crear una nueva.
- Las migraciones se ejecutan **de forma explícita** (`docker compose run --rm core-api alembic upgrade head`), no automáticamente en producción.
- `notifications` aplica su propia revisión Alembic `0001` a `pesca_notifications` para suscripciones, notificaciones y eventos procesados. AMP-11 está registrada en docs/ampliaciones-das.md. Los campos técnicos de sesiones se verificarán antes de actualizar la Tabla 77.
- Nombres de restricciones e índices explícitos (convención de nombres en `MetaData`).

### 6.5 Script de creación de bases (✅)

`infra/postgres/init/01-crear-bases.sh` (LF), ejecutado por la imagen oficial de PostgreSQL en `/docker-entrypoint-initdb.d/`. Debe: crear los roles `CORE_DB_USER` y `NOTIF_DB_USER` con sus contraseñas desde variables de entorno; crear `pesca_core` (propietario: rol core) y `pesca_notifications` (propietario: rol notifications); `REVOKE CONNECT ... FROM PUBLIC` en ambas; ser idempotente en lo posible. **Solo se ejecuta cuando el volumen de datos está vacío**: documentar que recrearlas exige `docker compose down -v` (destruye datos) y advertirlo en el README.

✅ **AMP-08:** base `pesca_core_test` solo de desarrollo, con rol de pruebas independiente, creada si `CREATE_TEST_DB=true`, para pruebas de integración contra PostgreSQL real. Los tests deben fallar de forma segura si se apunta a una base distinta de la de pruebas; jamás limpiar ni migrar datos comerciales como parte de tests. No forma parte del despliegue de producción.

---

## 7. Seguridad (✅ ADR08, RNF07, RNF08, RD20)

### 7.1 Contraseñas

- **Argon2id** con `argon2-cffi` (`argon2.PasswordHasher`, tipo ID). Parámetros configurables por entorno, con valores por defecto del perfil recomendado por RFC 9106. Tras un login correcto, si `check_needs_rehash` indica, **rehashear**.
- Política: mínimo **10** caracteres (**12** para administrador), máximo 128, al menos una letra y un dígito. **No** recortar ni modificar la contraseña. Nunca almacenarla ni registrarla.
- En login con correo inexistente, **verificar contra un hash ficticio** para igualar tiempos (evita enumeración por tiempo).
- Mensaje de error de credenciales **genérico** ("Credenciales inválidas"). Una cuenta deshabilitada solo se revela (403) **después** de validar la contraseña.

### 7.2 Access token JWT

- Algoritmo **HS256** con `JWT_SECRET` (≥ 32 bytes aleatorios) (✅ aprobado). Vida: `ACCESS_TOKEN_MINUTES` (def. **15**). Se valida **explícitamente** `alg`, `iss`, `aud`, `exp`.
- Claims: `iss`, `aud`, `sub` (id de usuario), `sid` (id de sesión), `rol`, `jti`, `iat`, `exp`, `typ="acceso"`.
- El `rol` del token es **informativo**: `core-api` re-lee usuario y sesión de la BD en cada solicitud protegida y usa **el rol de la BD** como autoridad.
- Evolución opcional (EdDSA/RS256 para que `notifications` solo pueda verificar, no emitir) requiere ADR.

### 7.3 Refresh token y sesiones (✅ AMP-01)

- Token **opaco** aleatorio (≥ 256 bits, `secrets.token_urlsafe`), guardado solo como SHA-256 en `sesiones.refresh_token_hash`.
- Entrega en **cookie** `pdp_refresh`: `HttpOnly`, `SameSite=Strict`, `Path=/api/v1/auth`, `Secure` según `COOKIE_SECURE` (`false` solo en desarrollo HTTP local, `true` en cualquier despliegue con HTTPS).
- **Rotación**: cada renovación emite un refresh nuevo e invalida el anterior. La **reutilización** de un refresh ya rotado revoca la sesión (motivo `ROTACION_REUTILIZADA`). Para ello, conservar hashes previos según AMP-11 y serializar la rotación con bloqueo de fila y transacción; un token desconocido no revoca sesiones ajenas. Verificar que la revocación se confirma antes de responder 401. El frontend coordina una sola renovación simultánea (single-flight).
- Duración absoluta de sesión `REFRESH_TOKEN_DAYS` (def. **7**); rotar el token no amplía ese vencimiento.
- El frontend guarda el access token **solo en memoria** (nunca `localStorage`/`sessionStorage`); al cargar la app intenta una renovación silenciosa por cookie.
- **Cierre de sesión** (idempotente, 204): revoca la sesión (por `sid` del access token o por la cookie), borra la cookie y el cliente descarta el access token. Efecto inmediato en `core-api` porque cada solicitud verifica `sesiones.fecha_revocacion`.
- Se revocan **todas** las sesiones de un usuario al: desactivarlo, cambiar su rol o cambiar su contraseña (implementado en Etapa 2).

### 7.4 Autorización (RBAC + propiedad)

- Dependencia FastAPI reutilizable `requiere_roles(*roles)`; combinar con verificación de **propiedad del recurso** (RD09, RNF08). El backend **siempre** valida; ocultar opciones en la interfaz no es seguridad.
- Recurso ajeno → **404** (no 403) cuando revelar su existencia sea un riesgo.
- Matriz completa en la sección 8.

### 7.5 ✅ Validación coherente en `notifications` (AMP-07 — decisión del DAS corregido)

`notifications` comprueba cada solicitud protegida mediante `POST /internal/v1/sesiones/validar` de `core-api`. El servicio core valida el JWT, sesión activa/no expirada/no revocada, identidad, rol actual y estado de la cuenta. La respuesta contiene exclusivamente la identidad y permisos necesarios. No compartir JWT_SECRET con notifications; core es la autoridad única de validación.

La interfaz interna requiere autenticación de servicio con secreto independiente, no se publica en Nginx y no aparece en el contrato público. Usar timeout acotado y rechazar solicitudes cuando no se pueda comprobar la sesión (503 para indisponibilidad; 401/403 para credenciales inválidas o permisos insuficientes). No almacenar caché positiva que permita reutilizar credenciales revocadas. Notifications nunca consulta pesca_core. No crear listas de revocación replicadas ni eventos de revocación para esta solución.

Las operaciones protegidas de notifications responden 503 cuando core-api está indisponible. La publicación comercial sigue desacoplada del consumidor y una sesión revocada pierde acceso de inmediato en ambos servicios.

### 7.6 Cuenta administrativa inicial (✅ AMP-05, RD20)

- Solo por comando: `python -m app.cli crear-admin` (dentro del contenedor: `docker compose run --rm core-api python -m app.cli crear-admin`).
- Datos: `ADMIN_INICIAL_CORREO`, `ADMIN_INICIAL_NOMBRE` y contraseña desde `ADMIN_INICIAL_CLAVE` **o**, si falta, solicitud interactiva con `getpass`. Política de 12 caracteres.
- **Idempotente**: si el correo ya existe, no modifica nada y lo informa. Nunca imprime ni registra la contraseña.
- **No existe endpoint** para crear administradores. El registro público rechaza el rol `ADMINISTRADOR` (CU10, flujo alterno) con 422/403.
- El README indicará retirar `ADMIN_INICIAL_CLAVE` del `.env` tras la creación.

### 7.7 Otras protecciones

- Cabeceras en Nginx: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` restrictiva y CSP (`default-src 'self'` e `img-src` con autorización para las teselas de OpenStreetMap).
- CORS: mismo origen vía Nginx; `CORS_ORIGINS` vacío por defecto (solo para el servidor de desarrollo de Vite si fuese necesario).
- Contenedores Python como **usuario no root**. Imágenes mínimas (`-slim`/`alpine`). `.dockerignore` en cada servicio.
- Nginx limita el login por IP de conexión a 10 solicitudes por minuto, con ráfaga de 10 incluyendo la inicial. Devuelve 429 y `Retry-After` al exceder la cuota. El bloqueo por cuenta y la rotación de `JWT_SECRET` sin pérdida global de sesiones quedan como deuda técnica.

---

## 8. Roles y permisos (Tabla 7 del DAS, ✅ obligatoria en backend **y** UI)

| Funcionalidad | Pescador | Restaurante | Administrador |
|---|---|---|---|
| Iniciar sesión | Sí | Sí | Sí |
| Administrar perfil propio | Sí | Sí | Sí |
| Registrar embarcaciones propias | Sí | No | No |
| Supervisar embarcaciones | Propias | No | Todas |
| Solicitar turno de desembarque | Sí | No | No |
| Administrar atención de turnos | No | No | Sí |
| Registrar y publicar lotes | Sí | No | No |
| Consultar catálogo | Sí | Sí | Sí |
| Administrar inventario | Propio | No | Supervisión |
| Crear pedidos | No | Sí | No |
| Aceptar o rechazar pedidos | Propios | No | No |
| Consultar pedidos | Propios | Propios | Todos |
| Suscribirse a ofertas | No | Sí | No |
| Gestionar restricciones de especies | No | No | Sí |
| Consultar trazabilidad | Propia | Compras propias | Completa |
| Consultar tarifas y rutas | Propias | Propias | Todas |
| Gestionar despachos y entregas | No | No | Sí |
| Administrar usuarios y roles | No | No | Sí |
| Consultar reportes | Propios | Propios | Generales |

Cuentas: pescador y restaurante se **autoregistran**; administrador **solo** por procedimiento autorizado (RD20).

---

## 9. Requerimientos funcionales — estado

| RF | Descripción | Etapa | Estado |
|---|---|---|---|
| RF01 | Registro y publicación de lotes | 4 | ✅ Implementado y verificado (CU02) |
| RF02 | Turnos de desembarque (cola FIFO) | 3 | ✅ Implementado y verificado (PF02, CU01 y CU14) |
| RF03 | Suscripción y notificación de ofertas | 6 | ✅ Implementado y verificado (CU04 y CU05, `infra/verificacion/etapa6.py`) |
| RF04 | Construcción de pedidos personalizados | 5 | ✅ Verificado (CU06, con parámetros referenciales configurados) |
| RF05 | Cálculo de tarifas logísticas | 7 | ✅ Strategy verificada con distancia de red y conservación del precio (CU07). |
| RF06 | Historial de capturas | 4/8 | ✅ Historial propio y consultas por periodo y embarcación verificados (CU09 y CU24). |
| RF07 | Búsqueda e indexación de lotes | 4 | ✅ Implementado y verificado (CU08 e índice AVL) |
| **RF08** | **Registro de usuarios** | **1** | ✅ implementar |
| **RF09** | **Autenticación (inicio y cierre de sesión)** | **1** | ✅ implementar |
| RF10 | Administración de perfiles y permisos | 1 / 2 | ✅ Implementado y verificado (PF10, CU12 y CU25) |
| RF11 | Registro de embarcaciones | 2 | ✅ Implementado y verificado (PF11, CU13) |
| RF12 | Control de estados de desembarque | 3 | ✅ Implementado y verificado (PF12, CU14) |
| RF13 | Gestión del catálogo | 4 | ✅ Implementado y verificado (CU08) |
| RF14 | Control de inventario | 4/5/7 | ✅ Existencias, ajustes, compromisos y despacho transaccional verificados (CU15, CU16 y CU20). |
| RF15 | Borradores de pedidos (guardar, recuperar, deshacer) | 5 | ✅ Verificado (CU16) |
| RF16 | Confirmación de pedidos (aceptar/rechazar) | 5 | ✅ Verificado (CU17) |
| RF17 | Estados de pedidos | 5 | ✅ Ciclo completo verificado, incluido despacho, entrega y cancelación condicionada (CU18 y CU20). |
| RF18 | Planificación de rutas (grafos) | 7 | ✅ BFS, DFS, Dijkstra y seguimiento referencial verificados (CU19). |
| RF19 | Control de especies y restricciones (vedas) | 3 | ✅ Implementado y verificado (CU03 y regla de vigencia) |
| RF20 | Consulta de trazabilidad | 4 (inicial) / 8 | ✅ Origen, movimientos, operaciones, ruta y auditoría según rol verificados (CU09, CU23 y CU24). |
| RF21 | Gestión de despachos | 7 | ✅ Despacho y entrega verificados con PostgreSQL y RabbitMQ (CU20). |
| RF22 | Administración de notificaciones | 6 | ✅ Implementado y verificado (consulta propia, contador, lectura y permisos) |
| RF23 | Panel de administración | 1/8 | ✅ Cuentas, embarcaciones, inventario y pedidos con datos persistidos (CU21). |
| RF24 | Generación de reportes | 8 | ✅ Capturas, inventario, operaciones y entregas según rol y filtros (CU22). |

**Regla:** un RF solo pasa a «implementado» cuando existen su código, sus pruebas de aceptación (PF) y su verificación documentada. No declarar un RF como cumplido por existir una pantalla vacía.

RNF16 verificado en las Etapas 2 y 3 para los cambios de perfiles, cuentas, embarcaciones, turnos, especies y restricciones. RNF01 verificado para las operaciones de la cola FIFO enlazada.

### Requerimientos no funcionales (resumen aplicable)

RNF01 colas FIFO/pilas LIFO en O(1) · RNF02 estrategias de flete añadibles sin tocar las existentes · RNF03 publicar lote no depende del procesamiento de su notificación · RNF04 funciona en escritorio y móvil · RNF05 capas separadas · RNF06 índices arbóreos balanceados verificables · **RNF07 sin contraseñas en texto plano** · **RNF08 el backend rechaza solicitudes no autorizadas** · RNF09 sin existencias negativas ni descuentos duplicados · RNF10 persistencia tras reinicio · RNF11 usabilidad · RNF12 ≥ 95 % de solicitudes < 2 s (condiciones controladas y documentadas) · RNF13 fallos controlados sin pedidos duplicados · RNF14 contratos documentados · RNF15 testeabilidad · RNF16 auditoría (acción, usuario, fecha, entidad) · RNF17 escalabilidad identificada · RNF18 observabilidad.

---

## 10. Reglas de negocio (✅ RD01–RD20; el código debe hacerlas cumplir en backend)

| RD | Regla | Etapa |
|---|---|---|
| RD01 | Todo lote asociado a embarcación identificada y a un registro de desembarque | 4 |
| RD02 | No publicar lotes de especies con restricción vigente | 3/4 |
| RD03 | El lote requiere un turno propio en `DESEMBARQUE_FINALIZADO` o `DESPACHADA` al registrarse. Publicar exige además una especie habilitada | 4 |
| RD04 | El pedido valida corte y empaque configurados y hielo opcional desde 0 kg. El hielo positivo requiere tarifa configurada | 5 |
| RD05 | Identificadores únicos (UUID) en usuarios, embarcaciones, lotes, turnos y pedidos | todas |
| RD06 | Cantidades > 0 | 4/5 |
| RD07 | Precio por kg > 0 | 4 |
| RD08 | Turnos atendidos en orden FIFO | 3 |
| RD09 | Pescador solo modifica sus embarcaciones y lotes | 2/4 |
| RD10 | Solo lotes publicados, habilitados y con existencias son solicitables | 5 |
| RD11 | No confirmar pedido cuya cantidad supere el inventario disponible | 5 |
| RD12 | Aceptar un pedido descuenta/compromete cantidades en una operación consistente | 5 |
| RD13 | Un pedido no genera más de una afectación de inventario por la misma operación (idempotencia) | 5 |
| RD14 | Pedidos aceptados cancelables antes del despacho, restituyendo lo comprometido | 5 |
| RD15 | Embarcaciones, lotes y pedidos solo cambian a estados permitidos | 3/4/5 |
| RD16 | Alertas de ofertas según especies suscritas | 6 |
| RD17 | Importe = cantidades × precios + servicios adicionales + costo estimado de transporte | 5/7 |
| RD18 | El pedido conserva los precios acordados al enviarse | 5 |
| RD19 | Historial de operaciones confirmadas no eliminable por funciones ordinarias | todas |
| **RD20** | **Cuentas administrativas solo por procedimientos autorizados** | **1** |

### 10.1 Estados (Tablas 11–13 del DAS)

**Embarcación — ✅ estado DERIVADO (AMP-06), no almacenado.** La tabla `embarcaciones` (`id, pescador_id, nombre, matricula`, + fechas de auditoría si se aprueban) **no tiene columna de estado**. El estado operativo se **deriva del turno de desembarque más reciente** de la embarcación (orden: `fecha_solicitud` descendente, desempate por `id`), manteniendo **un registro por ciclo**:

| Condición | Estado mostrado |
|---|---|
| La embarcación no tiene ningún turno | **Registrada** |
| Último turno `EN_ESPERA` | **En espera** |
| Último turno `ATRACADA` | **Atracada** |
| Último turno `DESEMBARCANDO` | **Desembarcando** |
| Último turno `DESEMBARQUE_FINALIZADO` | **Desembarque finalizado** |
| Último turno `DESPACHADA` | **Despachada** (puede iniciar un nuevo ciclo con una nueva solicitud) |

- Cada **ciclo = un registro** en `turnos_desembarque` con su propio `id`; ese `id` es el **`desembarque_id`** que referencian los lotes (RD01/RD03). Los ciclos anteriores **nunca se sobrescriben ni se borran** (RD19).
- `turnos_desembarque.estado`: `VARCHAR` + `CHECK` ∈ {`EN_ESPERA`, `ATRACADA`, `DESEMBARCANDO`, `DESEMBARQUE_FINALIZADO`, `DESPACHADA`}.
- Restricción «un único turno activo por embarcación» (DAS 4.5.4): índice único parcial sobre `embarcacion_id` donde `estado <> 'DESPACHADA'`.
- Transiciones permitidas (RD15): `EN_ESPERA → ATRACADA → DESEMBARCANDO → DESEMBARQUE_FINALIZADO → DESPACHADA`. Implementar con patrón **State**. Solo el **administrador** las ejecuta (CU14); el **pescador** solicita el turno (CU01).
- La API expone `estado_operativo` calculado por consulta (o vista); **prohibido** duplicarlo en una columna.
- 🟡 **Historial de transiciones por ciclo** (para conservar la fecha de cada cambio, no solo inicio/fin): tabla `historial_turno(id, turno_id, estado_anterior, estado_nuevo, usuario_id, fecha)` de solo inserción. El DAS no la incluye; **formalizar con ADR/AMP antes de crearla** (Etapa 3).
- RD03: el alta comprueba que el turno sea propio y esté en `DESEMBARQUE_FINALIZADO` o `DESPACHADA`. La publicación vuelve a validar la especie (figuras históricas 13, 16 y 19).

**Lote:** `REGISTRADO`, `PUBLICADO`, `AGOTADO`, `RETIRADO`. Disponibilidad = `cantidad_fisica − cantidad_comprometida`. Un lote `AGOTADO` puede volver a `PUBLICADO` por restitución válida. Transiciones según Figura 20: REGISTRADO→PUBLICADO o RETIRADO; PUBLICADO→AGOTADO o RETIRADO; AGOTADO→PUBLICADO (disponibilidad positiva y habilitado) o RETIRADO (retiro permitido). RETIRADO conserva historial.

**Pedido:** `BORRADOR`, `PENDIENTE`, `CONFIRMADO`, `EN_PREPARACION`, `EN_TRANSITO`, `ENTREGADO`, `RECHAZADO`, `CANCELADO`. Terminales: `ENTREGADO`, `RECHAZADO`, `CANCELADO`. Los `PENDIENTE` **no comprometen** inventario; la confirmación **re-verifica** disponibilidad. Transiciones de Figura 21: `BORRADOR→PENDIENTE`, `PENDIENTE→CONFIRMADO|RECHAZADO|CANCELADO`, `CONFIRMADO→EN_PREPARACION|CANCELADO`, `EN_PREPARACION→EN_TRANSITO|CANCELADO`, `EN_TRANSITO→ENTREGADO`. Cancelación por comprador antes del despacho, libera compromiso si existe. Despacho descuenta stock físico y libera compromiso en una transacción; entrega no vuelve a descontar. Cada pedido contiene lotes de un mismo pescador; el envío exige detalles, destino y flete calculado.

---

## 11. Patrones, estructuras de datos y algoritmos

El DAS nombra los siguientes elementos (✅ obligatorios, ⏳ en su etapa). **No introducir patrones o estructuras no previstos sin ADR.**

| Elemento | Ubicación | Etapa |
|---|---|---|
| **Repository** (`RepositorioUsuario` y demás) | `domain/interfaces` + `infrastructure/repositories` | 1 → |
| **Factory Method** (`LotePescaFactory`) | `domain/patterns` | 4 |
| **Builder** (`PedidoBuilder`) | `domain/patterns` | 5 |
| **State** (ciclos de vida de embarcación/turno, lote, pedido) | `domain/patterns` | 3–5 |
| **Strategy** (`EstrategiaCalculoFlete` + implementaciones; `ServicioFlete`) | `domain/patterns` | 5 (base), 7 (completar) |
| **Transactional Outbox** (`RegistroOutbox`, `PublicadorOutbox`, `EventoDominio`) | `infrastructure/events`, `outbox-relay` | 4–6 |
| **Cola FIFO** `ColaTurnosFIFO` (nodos `NodoCola`, `frente`, `final`, `longitud`; `encolar`, `desencolar`, `consultar_frente`, `esta_vacia`) — O(1) | `domain/structures` | 3 |
| **Pila LIFO** para deshacer cambios de borradores (persistida en `cambios_borrador`) — O(1) | `domain/structures` | 5 |
| **Árbol AVL** como índice auxiliar de lotes (reconstruible desde PostgreSQL) | `domain/structures` | 4 |
| **Grafo ponderado** (`destinos_logisticos`, `aristas_logisticas`), recorridos **BFS/DFS** y **caminos mínimos** | `domain/structures` | 7 |

Notas:
- Las estructuras son **implementaciones propias** (ADR11): la FIFO y el AVL son propios. `heapq` sirve de frontera de prioridad en Dijkstra sobre el grafo propio y BFS usa `ColaTurnosFIFO`. PostgreSQL sigue siendo la **fuente de verdad**; las estructuras son auxiliares y se **sincronizan con lo confirmado** y se pueden reconstruir.
- Dijkstra está ratificado para la Etapa 7 y requiere pesos no negativos. El grafo usa conexiones bidireccionales. Las zonas con nodos georreferenciados cotizan con el camino más corto desde el DPA de Pucusana. La ruta de salida se conserva en la base.
- Cada estructura debe tener pruebas unitarias que verifiquen su comportamiento y su complejidad esperada (RNF01, RNF06).
- Principios **SOLID** y alta cohesión/bajo acoplamiento son criterio de revisión.

### 11.1 Mensajería y eventos (⏳ Etapas 4–6)

- Sobre (envelope) JSON: `{"evento_id": UUID, "tipo": "lote.publicado", "version": 1, "ocurrido_en": ISO-8601 UTC, "correlacion_id": UUID, "datos": {...}}`.
- `registros_outbox` (DAS: `id, evento_id, contenido, publicado, intentos`); columnas auxiliares (`tipo`, `creado_en`, `publicado_en`, `ultimo_error`) requieren AMP.
- El evento se inserta **en la misma transacción** que la operación comercial.
- `outbox-relay`: sondeo con `SELECT … FOR UPDATE SKIP LOCKED`, *publisher confirms*, reintentos con *backoff*, entrega **al menos una vez**.
- `notifications`: cola durable, `ack` manual, cola de mensajes fallidos (DLQ); **idempotencia** insertando en `eventos_procesados` (PK `evento_id`) **en la misma transacción** que crea la notificación.
- Eventos previstos en el DAS: publicación de lote y actualización de pedido. Las operaciones comerciales persisten en Outbox desde la Etapa 4. Desde la Etapa 6 el relay confirma la publicación con RabbitMQ y el consumidor confirma la recepción después de la transacción. Los eventos pendientes se conservan durante interrupciones.

### 11.2 Confirmación de pedidos (⏳ Etapa 5, ADR09)

Transacción única: bloquear filas de inventario (`SELECT … FOR UPDATE`, orden determinista para evitar *deadlocks*) → verificar existencias (RD11) → comprometer cantidades (RD12) → registrar `movimientos_inventario` → registrar `historial_pedido` y evento en outbox. Operación idempotente (RD13). Pruebas de concurrencia obligatorias.

---

## 12. Infraestructura, entorno y Windows

### 12.1 Variables de entorno (`.env.example` versionado con marcadores; `.env` real **ignorado por Git**)

| Variable | Uso |
|---|---|
| `APP_ENV` | `development` / `production` |
| `WEB_PORT` | Puerto del host para `web` (def. 8080) (✅ AMP-04) |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Superusuario de la instancia (solo para inicialización) |
| `CORE_DB_NAME`, `CORE_DB_USER`, `CORE_DB_PASSWORD` | Rol y base de `core-api` (relay tendrá sus propias credenciales limitadas en Etapa 6) |
| `NOTIF_DB_NAME`, `NOTIF_DB_USER`, `NOTIF_DB_PASSWORD` | Rol y base de `notifications` |
| `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` | Credenciales de RabbitMQ |
| `JWT_SECRET`, `JWT_ISSUER`, `JWT_AUDIENCE` | Firma y validación JWT |
| `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS` | Vida de los tokens |
| `COOKIE_SECURE` | `true`/`false` |
| `ARGON2_*` | Parámetros opcionales de Argon2id |
| `ADMIN_INICIAL_CORREO`, `ADMIN_INICIAL_NOMBRE`, `ADMIN_INICIAL_CLAVE` | Solo para `crear-admin` |
| `CORS_ORIGINS` | Vacío por defecto |
| `CREATE_TEST_DB` | AMP-08: base de pruebas aislada, solo desarrollo |
| `TEST_DB_USER`, `TEST_DB_PASSWORD` | Credenciales exclusivas de pruebas |
| `INTERNAL_AUTH_SECRET` | Secreto independiente para autenticar solicitudes internas según AMP-07. |
| `RELAY_DB_USER`, `RELAY_DB_PASSWORD` | Credenciales del rol del relay restringido a Outbox. |

Reglas: `.env.example` contiene **solo marcadores** (`CAMBIAR_...`), **nunca** valores reales. La aplicación **debe negarse a arrancar** en `production` si detecta marcadores, secretos < 32 bytes o `COOKIE_SECURE=false`. Cada servicio recibe **solo** las variables que necesita (no pasar `env_file` completo a todos). Usar `docker compose config` solo localmente (imprime secretos): no pegarlo en reportes.

### 12.2 Docker Compose

- Archivo `compose.yaml`. Redes: una red interna; **solo `web` publica puerto**.
- `healthcheck` en `postgres`, `rabbitmq`, `core-api`; `depends_on` con `condition: service_healthy` cuando proceda. Para 1A levantar primero postgres y rabbitmq, ejecutar la migración con `docker compose run --rm core-api alembic upgrade head` y después levantar core-api. No crear dependencias circulares. Web se completa en 1B; en 1A no se exige que todos los servicios arranquen si aún faltan los artefactos del frontend.
- Volúmenes con nombre para PostgreSQL y RabbitMQ (RNF10).
- `restart: unless-stopped` en servicios de larga ejecución.
- Construcción multietapa para `web` (Node → Nginx). Contenedores Python sin root.

### 12.3 Windows + VS Code (el usuario no ejecuta Linux nativo)

- Docker Desktop con backend **WSL2**. Terminal: PowerShell. Comandos de ejemplo siempre en PowerShell y con rutas relativas al repositorio.
- Mantener el repositorio **dentro del sistema de archivos de WSL o de Windows de forma consistente**; evitar montar `node_modules` desde el host hacia contenedores.
- El puerto 80 del host suele estar ocupado en Windows: usar `WEB_PORT`.
- Codex **no puede asumir** que Docker, Node o Python están instalados en el host: verifica con `docker --version`, `node --version`, `python --version` y reporta lo que no pudo ejecutar.

---

## 13. Diseño visual y experiencia de usuario (✅ obligatorio)

### 13.1 Identidad

Plataforma comercial B2B **real, moderna, elegante y profesional**, no un prototipo escolar. Inspiración: océano, comercio pesquero, logística.

**Tokens de color (definidos en `tailwind.config.ts` como tema extendido; prohibido usar hex sueltos en componentes):**

| Token | Hex | Uso |
|---|---|---|
| `marino` | `#0F172A` | Menú lateral, textos principales, fondos oscuros |
| `oceano` | `#0E7490` | Acción primaria, enlaces, foco |
| `turquesa` | `#14B8A6` | Acentos, indicadores, estados positivos (como relleno/borde) |
| `suave` | `#F8FAFC` | Fondo general de la app |
| `secundario` | `#64748B` | Texto secundario, bordes sutiles |
| `exito` / `aviso` / `error` | `#15803D` / `#B45309` / `#B91C1C` | Estados semánticos |

**Contraste (WCAG AA, obligatorio verificar):** texto blanco sobre `oceano` y `marino` ✔; **no usar `turquesa` como color de texto sobre fondo claro** (no alcanza 4.5:1): úsalo como fondo/borde con texto `marino`; `secundario` solo para texto ≥ 14 px sobre `suave`/blanco y comprobar la relación. Nunca transmitir información solo por color.

### 13.2 Tipografía, iconos, forma

- **Inter** autoalojada con `@fontsource-variable/inter` (sin CDN). Iconos **Lucide** (`lucide-react`).
- Bordes redondeados moderados (`rounded-lg`/`rounded-xl`), sombras suaves, espaciado equilibrado, jerarquía clara (títulos, subtítulos, cuerpo).
- Animaciones **suaves y discretas** (≤ 200 ms); respetar `prefers-reduced-motion`.

### 13.3 Componentes reutilizables (en `web/src/components/ui/`)

`Button`, `Input`, `Select`, `Campo` (label + control + error + ayuda), `Card`, `Badge` (y `EstadoBadge`), `Dialogo`/`DialogoConfirmacion` (accesible, trampa de foco, `Esc`), `Toast` (sonner), `Tabla` (búsqueda, filtros, paginación — cuando corresponda), `Skeleton`, `EstadoVacio`, `EstadoError`, `CabeceraPagina`, `TarjetaIndicador`, `InsigniaPendiente`, `Sidebar`, `Topbar`.

### 13.4 Pantallas de la Etapa 1

- **Inicio público (`/`)**: identidad propia, propuesta de valor basada en lo que **dice el DAS**, acceso a registro e inicio de sesión. **Sin cifras, testimonios ni estadísticas inventadas.** Lo no implementado se describe como «Próximamente».
- **Inicio de sesión (`/iniciar-sesion`)** y **Registro (`/registro`)**: selector de tipo de cuenta (Pescador / Restaurante), validación en vivo, mostrar/ocultar contraseña, indicador de requisitos, errores del servidor mapeados a los campos, estados de carga. Tras registrar **no** se inicia sesión automáticamente (CU10): se redirige a inicio de sesión con aviso de éxito.
- **Estructura autenticada (`/app/...`)**: menú lateral colapsable (drawer en móvil), barra superior (usuario, rol, cierre de sesión con **diálogo de confirmación**), `main` con migas/cabecera.
- **Tres paneles diferenciados** (`/app/pescador`, `/app/restaurante`, `/app/administrador`) con navegación propia por rol. Cada módulo no implementado enlaza a una página «Módulo pendiente de implementación — Etapa N» con `InsigniaPendiente`; **no** simular datos.
- **Panel del administrador:** muestra indicadores **reales** de `GET /api/v1/administracion/resumen-usuarios` (conteo por rol y activos/inactivos). Panel de pescador y restaurante: datos de su cuenta y estado de los módulos; los indicadores sin datos reales usan `EstadoVacio`.
- Redirección tras login según rol; acceso a un panel ajeno → página 403 en español.

### 13.5 Pantallas posteriores (⏳)

Catálogo comercial (imágenes, precios, disponibilidad, filtros) · tablas con búsqueda/filtros/paginación · gráficos con **datos reales** · centro de notificaciones · seguimiento visual de pedidos · rutas con Leaflet · diálogos de confirmación de operaciones importantes · avisos visuales de confirmación.

### 13.6 Experiencia de usuario

- **Todo el texto de interfaz en español** (incluidos errores de validación, aria-labels, `<html lang="es-PE">`, títulos de pestaña).
- **Responsive**: móvil (≥ 360 px), tableta y escritorio; probar anchos 360, 768, 1280. Sin desbordamiento horizontal.
- **Formatos (usar `Intl` con `es-PE`, no formatear a mano):** moneda **soles `S/`** (`Intl.NumberFormat('es-PE', {style:'currency', currency:'PEN'})`), cantidades en **kilogramos** (`kg`), fechas `dd/mm/aaaa` y horas en **`America/Lima`**.
- **Accesibilidad:** navegación completa por teclado, foco visible, orden de tabulación lógico, `label` asociados, `aria-live` para avisos, roles ARIA correctos, enlace «Saltar al contenido», contraste AA.
- Todo control debe mostrar **estados de carga, error y vacío** cuando haga una operación o muestre datos.
- **Todo botón, formulario, filtro y gráfico debe funcionar de verdad** al implementar su módulo. Si el módulo no existe, el control no se muestra o aparece **deshabilitado y rotulado «Pendiente»**.

### 13.7 Imágenes y datos de demostración

- Fotografías de productos pesqueros solo con licencia apropiada (dominio público, CC0, CC BY/CC BY-SA). Registrar autor, URL de origen, licencia y fecha en `web/public/images/ATRIBUCIONES.md`. Sin *hotlinking*; imágenes optimizadas y con `alt` descriptivo en español. Prohibido presentar imágenes generadas por IA como productos reales. **El usuario descarga las imágenes** (Codex no asume acceso a Internet).
- Los datos ficticios se cargan solo con `python infra/verificacion/etapa8.py` en el proyecto Compose aislado autorizado para la Etapa 8. La interfaz muestra «Datos de demostración». Las pruebas usan la variante `--verificar` con su propio proyecto y volúmenes.
- **Prohibido:** estadísticas inventadas, cifras comerciales estáticas, gráficos con datos fijos, funcionalidades simuladas, testimonios falsos. Distancias, rutas y tarifas son **estimaciones/demostración** y deben rotularse así (RS11).

---

## 14. Frontend — estructura y autenticación

```
web/
├── Dockerfile              # multietapa Node → Nginx
├── nginx.conf
├── package.json  package-lock.json
├── vite.config.ts  tsconfig*.json  tailwind.config.ts  postcss.config.js
├── index.html              # lang="es-PE"
├── public/images/ATRIBUCIONES.md
└── src/
    ├── main.tsx  App.tsx            # App.tsx = artefacto previsto en el DAS (Tabla 74)
    ├── app/                         # router, proveedores, guardianes
    ├── components/ui/               # componentes reutilizables
    ├── features/auth/               # formularios, hooks, contexto de sesión
    ├── layouts/                     # PublicoLayout, AplicacionLayout
    ├── pages/                       # inicio, iniciar-sesion, registro, paneles, 403, 404, pendiente
    ├── lib/api/                     # cliente HTTP, tipos, manejo de errores
    ├── lib/formato.ts               # Intl es-PE
    └── test/                        # Vitest
```

- **Cliente HTTP:** envía `credentials: 'include'` solo a `/api/v1/auth/*` (cookie de refresh); añade `Authorization: Bearer` desde memoria; ante un 401 intenta **una** renovación y reintenta **una** vez; si falla, cierra sesión local y redirige.
- **Rutas:** `/`, `/iniciar-sesion`, `/registro`, `/app` (redirige por rol), `/app/pescador/*`, `/app/restaurante/*`, `/app/administrador/*`, `/403`, `*` (404).
- Los guardianes del frontend son **comodidad de UX**, no seguridad (el backend decide).
- Desarrollo: proxy de Vite hacia `core-api`. Producción: solo Nginx.

---

## 15. Pruebas (✅ Pytest y Vitest; RNF15)

### 15.1 Backend (Pytest)

- Unitarias de dominio sin BD (entidades, `GestorContrasenas`, `GestorJWT`, estructuras).
- Integración con **PostgreSQL real** (AMP-08) usando transacciones aisladas por prueba.
- Cobertura mínima orientativa: **≥ 80 %** en `domain` y `application`; **100 %** de las rutas de autorización cubiertas.
- Ejecución: `docker compose run --rm core-api pytest` (comando reproducible, documentado).

### 15.2 Frontend (Vitest + Testing Library)

Formularios (validación, errores, envío), guardián de rutas por rol, cliente HTTP (renovación y reintento), componentes clave (diálogo, campos).

### 15.3 Casos mínimos de la Etapa 1 (trazabilidad: PF08, PF09, PF23 parcial, PF10 parcial)

| Caso | Resultado esperado |
|---|---|
| Registro válido de pescador y de restaurante | 201; el hash en BD **no** es la contraseña y comienza con `$argon2id$` |
| Registro con correo duplicado (incluye mayúsculas/minúsculas distintas) | 409 `CORREO_DUPLICADO` |
| Registro con `rol=ADMINISTRADOR` o rol desconocido | Rechazado; no se crea usuario |
| Contraseña débil / correo inválido / campos vacíos | 422 con detalles por campo en español |
| Login correcto | 200, access token + cookie `pdp_refresh` (`HttpOnly`, `SameSite=Strict`) |
| Login con contraseña errónea / correo inexistente | 401 con el **mismo** mensaje |
| Login de cuenta inactiva (contraseña correcta) | 403 |
| `GET /usuarios/yo` sin token / token expirado / token manipulado / `alg=none` | 401 |
| Tras cerrar sesión, el access token anterior | 401 (revocación inmediata) |
| Renovación válida rota el refresh; reutilizar el refresh viejo revoca la sesión | Verificado |
| Pescador/restaurante accede a `administracion/resumen-usuarios` | 403 |
| Administrador accede a `administracion/resumen-usuarios` | 200 con conteos reales |
| `crear-admin` | Crea la cuenta; segunda ejecución no duplica; no imprime la clave |
| Rol cambiado en BD | El backend usa el rol de la BD, no el del token |

---

## 16. Criterios de aceptación de la Etapa 1

La Etapa 1 solo se considera **cumplida** cuando **todo** lo siguiente es verificable:

1. `docker compose up --build` levanta los **6 servicios**; solo `web` publica puerto.
2. Existen las bases `pesca_core` y `pesca_notifications`, cada una con su rol propio; el rol de una **no** accede a la otra.
3. `alembic upgrade head` crea `usuarios` y `sesiones` con todas las restricciones de la sección 6.2; `downgrade` funciona.
4. Registro de pescador y restaurante operativo desde la interfaz; el administrador **no** puede crearse desde el registro público.
5. `crear-admin` funciona de forma segura e idempotente (sección 7.6).
6. Inicio y cierre de sesión operativos; el cierre invalida el access token de inmediato.
7. Cada rol llega a **su propio panel**; el acceso cruzado muestra 403 y el backend lo rechaza.
8. Contraseñas con **Argon2id**; ningún secreto en el repositorio; `.env.example` solo con marcadores; el contenedor falla de forma controlada ante configuración insegura en `production`.
9. `notifications` y `outbox-relay` están **expresamente identificados como PENDIENTES**; `rabbitmq` corre pero sin uso funcional declarado.
10. UI **100 % en español**, responsive (360/768/1280), navegable por teclado, con estados de carga/error/vacío y contraste AA; paleta y tipografía según la sección 13.
11. **Sin datos inventados**: los indicadores muestran información real o estado vacío.
12. Pruebas Pytest y Vitest **ejecutadas con éxito** y con su salida adjunta en el reporte (no declarar «pasan» sin haberlas ejecutado).
13. README con instrucciones paso a paso para Windows + VS Code, verificación y *troubleshooting* (puerto ocupado, CRLF, volumen ya inicializado).
14. `docs/ampliaciones-das.md` actualizado (AMP-01 a AMP-08 y AMP-11) y deuda técnica explícita (validación interna de notifications pendiente, límite de intentos pendiente).

---

## 17. Registro de ampliaciones al DAS

| ID | Descripción | Estado |
|---|---|---|
| AMP-01 | Tabla `sesiones`; access token 15 min con `sid`; refresh token opaco rotatorio en cookie `HttpOnly` | ✅ APROBADO |
| AMP-02 | `usuarios.telefono`, `fecha_creacion`, `fecha_actualizacion`; `iniciar_sesion` devuelve un objeto de resultado (access + refresh) en lugar de `str`; esquemas Pydantic en lugar de `dict` | ✅ APROBADO |
| AMP-03 | Rutas del proxy: `/api/v1/` y `/api/notificaciones/v1/` | ✅ APROBADO |
| AMP-04 | Puerto del host configurable `WEB_PORT` (def. 8080); el puerto interno sigue siendo 80 | ✅ APROBADO |
| AMP-05 | Creación de administrador por CLI (RD20); sin endpoint público | ✅ APROBADO |
| AMP-06 | Estado de embarcación **derivado** del turno de desembarque más reciente; un registro por ciclo | ✅ APROBADO (la tabla `historial_turno` queda 🟡) |
| AMP-07 | Validación REST interna de sesiones en core-api, sin acceso cruzado a BD (sección 7.5) | ✅ APROBADO en DAS corregido; implementación Etapa 6 |
| AMP-08 | Base `pesca_core_test` aislada, solo de desarrollo | ✅ APROBADO (ratificado el 30/11/2026) |
| AMP-09 | Identificar datos ficticios y cargarlos mediante un comando explícito en proyecto Compose aislado | ✅ Mecanismo aislado en el alcance autorizado de la Etapa 8 |
| AMP-10 | Tabla `historial_turno` (historial de transiciones por ciclo) | 🟡 PROPUESTO; Etapa 3 |
| AMP-11 | Columna `refresh_hashes_usados` para detectar reutilización de credenciales rotadas (sección 6.2) | ✅ APROBADO (ratificado el 30/11/2026) |
| AMP-12 | Trazabilidad consultada a partir de tablas existentes | Registrada en el cierre documental |
| AMP-13 | Organización interna simplificada de notifications | Registrada en el cierre documental |
| AMP-14 | Registro manual con importe acordado, propiedad, auditoría y estado independiente | ✅ Aprobada por Jeremies el 17/12/2026 |

Cada ampliación se documenta en `docs/ampliaciones-das.md` con: contexto, decisión, alternativas, consecuencias, requerimientos afectados y vistas del DAS a actualizar.

---

## 18. Procedimiento de trabajo para Codex

### 18.1 Antes de escribir código

1. Lee este archivo completo y los documentos de `docs/`.
2. Identifica **etapa y bloque** de la tarea y los RF/RD/CU/RNF implicados.
3. Verifica que lo solicitado **no pertenezca a una etapa posterior** (no adelantes trabajo «de paso»).
4. Declara tus supuestos en una frase si algo es ambiguo y continúa **solo** si no contradice el DAS.

### 18.2 Cambios arquitectónicos

El equipo ratificó AMP-08 y AMP-11 el 30/11/2026. Cualquier cambio de tecnología, patrón, contrato, esquema de datos o responsabilidad respecto del DAS o de este archivo requiere un **ADR/AMP** (contexto, decisión, alternativas, consecuencias, requerimientos afectados) **aprobado antes** de implementarlo. Sin aprobación: **no lo hagas**.

### 18.3 Cuándo detenerte y reportar

Detente y escribe la entrada en `docs/inconsistencias.md` (con referencia a la sección del DAS) cuando: (a) dos fuentes se contradigan; (b) falte un detalle necesario no cubierto aquí; (c) una regla sea irrealizable tal como está escrita; (d) la tarea exija violar una prohibición. Propón una resolución, pero **no la apliques como definitiva**.

### 18.4 Formato obligatorio del reporte al terminar cada tarea

1. **Resumen** (qué se hizo, bloque y etapa).
2. **Archivos creados/modificados** con **ruta exacta**.
3. **RF / RD / CU / RNF cubiertos** y **pruebas de aceptación** (PF) asociadas.
4. **Comandos ejecutados y su salida real relevante** (pruebas, linters, migraciones), con secretos, tokens y datos sensibles redactados. Si algo **no se pudo ejecutar**, decirlo explícitamente y por qué.
5. **Desviaciones** respecto de este archivo o del DAS (idealmente ninguna) y su justificación.
6. **Pendientes y deuda técnica** conocidos.
7. **Siguientes pasos de verificación** para el usuario (Windows/VS Code).

Está **prohibido** afirmar que algo funciona, que las pruebas pasan o que un RF está cumplido sin haberlo verificado. Está prohibido marcar «completado» lo parcial.

### 18.5 Definición de «terminado» (DoD)

Código con tipos y lint limpios · pruebas escritas y ejecutadas · migraciones con `downgrade` · sin secretos · documentación actualizada · cumple permisos del backend · UI en español con estados de carga/error/vacío · reporte según 18.4.

### 18.6 Lista de verificación para el revisor (Claude)

Trazabilidad RF→código→prueba · aislamiento de capas (dominio sin frameworks) · ausencia de acceso cruzado entre bases · RBAC y propiedad en backend · manejo de secretos y cookies · hash Argon2id · no registro de datos sensibles · ausencia de funcionalidades o datos simulados · cumplimiento de la paleta, idioma y accesibilidad · coherencia con ADR01–ADR14 y con la sección 17.

---

## 19. Prohibiciones (resumen)

1. No modificar decisiones del DAS ni de la sección 17 sin ADR/AMP aprobado.
2. No usar servicios de pago obligatorios ni CDN externos para activos de la aplicación.
3. No simular funcionalidades, datos, estadísticas, gráficos ni estados de servicios.
4. No almacenar contraseñas en claro ni usar hashes distintos de Argon2id; no guardar tokens en `localStorage`/`sessionStorage`.
5. No exponer puertos de BD, RabbitMQ, `core-api` o `notifications` al host (salvo override de desarrollo en `127.0.0.1`).
6. No acceder a una base de datos desde un servicio que no sea su propietario; excepción limitada de Outbox para el relay conforme a 3.3. No crear FK entre bases.
7. No poner reglas de negocio en controladores, componentes de UI ni migraciones.
8. No usar `float` para dinero o cantidades.
9. No editar migraciones ya aplicadas; no commitear `.env`, claves ni datos reales.
10. No adelantar funcionalidades de etapas posteriores.
11. No inventar versiones de dependencias, requisitos, reglas de negocio ni referencias al DAS.
12. No presentar datos de demostración como reales ni omitir su rotulación.
13. No reproducir contenido con derechos de autor ni usar imágenes sin licencia registrada.

---

## 20. Referencias rápidas del DAS

Requerimientos: sec. 2.4 (RF), 2.5 (RNF), 2.6 (RD y estados), 2.7 (restricciones RS01–RS14) · Matriz de permisos: 2.3.3 · Trazabilidad: 2.8 · Componentes y módulos MOD01–MOD14: 3.1 y 3.5 · Tecnologías: 3.9 · ADR01–ADR14: 3.10 · Casos de uso (CU10, CU11, CU12, CU25): 4.1.3 · Clases de usuarios y autenticación: 4.2.2.1 (Fig. 7) · Secuencia de autenticación: 4.3.2.1 (Fig. 15) · Paquetes: 4.4.3 (Fig. 25) · Artefactos: 4.4.4 · Interfaces: 4.4.5 · Datos: 4.5 · Despliegue y puertos: 4.7.

Fin de AGENTS.md
