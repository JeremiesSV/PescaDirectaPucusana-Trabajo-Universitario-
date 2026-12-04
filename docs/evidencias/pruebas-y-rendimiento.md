# Pruebas, seguridad y rendimiento · Etapa 8

Ejecución de Etapa 8 del 1 de diciembre de 2026, hora de Lima. Docker Desktop en Windows, motor Linux 29.9.3 con 16 CPU lógicas y aproximadamente 15,3 GiB de RAM asignada. PostgreSQL 17.5 y RabbitMQ 4.1.4 en contenedores locales. La verificación de negocio se ejecutó con volúmenes aislados y datos ficticios.

La repetición del 3 de diciembre se registra en el [acta de verificación final](verificacion-cierre.md).

## Resultado de pruebas y compatibilidad

| Comprobación | Resultado |
|---|---|
| Backend con Pytest y PostgreSQL | **58 aprobadas** en 9,34 s en la última ejecución. Ruff pasó en core y en los guiones de Etapa 8. Incluye autenticación, transiciones, migraciones reversibles, AVL, inventario concurrente, permisos y reportes. |
| Frontend con Vitest y TypeScript | **23 aprobadas** en 9 archivos y compilación de producción correcta. Incluye restauración de sesión, reportes y trazabilidad. |
| Flujo completo | El pescador completó el ciclo de desembarque y publicó dos lotes. El restaurante se suscribió, cursó el pedido y consultó su compra. El administrador supervisó el ciclo y registró el despacho y la entrega. El pedido persistió por S/ 90,25 y el comprador recibió los avisos. |
| Despacho concurrente | Dos solicitudes concurrentes produjeron un único movimiento. El lote probado pasó de 10 kg físicos y 3 comprometidos a 7 kg y 0 comprometidos. La entrega conservó el saldo. |
| Regresión de mensajería | Se verificaron recuperación tras avería de RabbitMQ, reintentos, deduplicación, cola fallida y continuidad comercial con el consumidor detenido. |
| Seguridad | HTTP 429 con Retry-After al undécimo intento de la prueba, ACL verificadas en PostgreSQL, acceso cruzado entre bases denegado y rutas internas inaccesibles desde Nginx. Un restaurante ajeno recibió 404 y su reporte de compras quedó vacío. |
| Persistencia | La venta, su trazabilidad y la lectura de avisos conservaron los mismos resultados tras reiniciar los seis servicios aislados. |
| Dependencias | `pip-audit` terminó sin avisos conocidos en los paquetes instalados de las tres imágenes Python actualizadas. `npm audit` devolvió cero avisos. `pip check` pasó en las tres imágenes Python. La revisión abarca los avisos publicados para los paquetes, con el sistema operativo base fuera de este alcance. |
| Despliegue de desarrollo | Las dos rutas de salud y la interfaz respondieron HTTP 200 en localhost:8080. La API de reportes sin sesión respondió HTTP 401. Coincidieron los conteos comerciales y las huellas de credenciales antes y después. Las revisiones activas son core 0006 y notificaciones 0001. |
| Navegador | Chrome a 1440 px y 390 px, con sesión real, cifras persistidas y sin desborde horizontal de página en las cinco vistas capturadas. |

FastAPI 0.165.0 y Starlette 1.10.0 se probaron juntos. Core usa PyJWT 2.15.1, pydantic-settings 2.16.3, Pytest 9.2.0 y httpx2 2.17.0 para TestClient. Las tres imágenes Python usan pip 26.3. httpx2 eliminó la advertencia de compatibilidad de TestClient. El build web conserva avisos de Rollup por anotaciones en Zod y la instalación puede advertir que `whatwg-encoding` está deprecado. La compilación y Vitest finalizaron correctamente.

## RNF12 · Ensayo HTTP

Se utilizó `python infra/verificacion/etapa8.py --verificar`. El destino fue Nginx por el socket IPv4 publicado en `127.0.0.1:18089`. La base aislada tenía dos lotes de demostración y un pedido entregado. Se efectuó un calentamiento por endpoint, seguido por 40 solicitudes GET autenticadas por endpoint en grupos de cuatro trabajadores. Cada medición incluye conexión, HTTP, JSON y la operación de servidor. El p95 usa el rango `ceil(0,95 × N)`. El umbral requiere que al menos el 95 % termine estrictamente en menos de 2 000 ms.

| Endpoint o conjunto | Muestras | p95 (ms) | Máximo (ms) | Menos de 2 000 ms |
|---|---:|---:|---:|---:|
| Catálogo | 40 | 54,40 | 88,25 | 40/40 |
| Reporte de inventario | 40 | 66,64 | 81,13 | 40/40 |
| Reporte de ventas | 40 | 80,60 | 85,67 | 40/40 |
| Trazabilidad de compra | 40 | 92,00 | 96,66 | 40/40 |
| Notificaciones | 40 | 55,46 | 70,30 | 40/40 |
| **Total** | **200** | **81,13** | **96,66** | **200/200** |

**Resultado.** El ensayo de lectura en IPv4 alcanzó el umbral. El RNF se registra como parcial por falta de mediciones de escritura, volumen comercial, clientes remotos y escalado. Una corrida preliminar por el nombre `localhost` tuvo p95 de 2 084,19 ms y 0/200 por debajo de 2 s. Se conserva como observación de la ruta de acceso desde el cliente Windows. El servicio publica solo IPv4 de forma predeterminada. Una comprobación pareada de salud con urllib en el entorno final de desarrollo registró 2 029–2 093 ms para localhost y 5,37–5,70 ms para 127.0.0.1, tres solicitudes por ruta.

## AVL · Costo de reconstrucción

La prueba usa el AVL real y ofertas sintéticas preconstruidas con precios deterministas. Cinco repeticiones, mediana de pared. Se mide la memoria en otra ejecución con `tracemalloc`. El pico refleja asignaciones de Python de la estructura, excluyendo las ofertas preconstruidas. La lectura de PostgreSQL, la serialización y el tiempo de red quedan fuera de este ensayo.

| Ofertas | Altura | Reconstrucción mediana (ms) | Recorrido completo mediano (ms) | Pico del índice (MiB) |
|---:|---:|---:|---:|---:|
| 100 | 8 | 0,73 | 0,06 | 0,010 |
| 1 000 | 12 | 9,22 | 0,57 | 0,093 |
| 10 000 | 16 | 135,16 | 8,94 | 0,917 |
| 50 000 | 19 | 871,29 | 50,89 | 4,579 |

La reconstrucción ocupa CPU en cada búsqueda y escala en O(N log N). Con 50 000 ofertas, la mediana de la construcción en la imagen final fue de 871,29 ms. Las filas, las entidades y la lista de resultados incrementan el consumo real respecto del valor de memoria medido. El p95 de la muestra comercial pequeña no se extrapola a ese volumen. [Código de medición](../../infra/verificacion/medir_avl.py)

## Reproducción

```powershell
python infra/verificacion/etapa8.py --verificar
docker build --target build -t pesca-web-pruebas-etapa8 ./web
docker run --rm pesca-web-pruebas-etapa8 npm test
docker run --rm pescadirectapucusana-core-api ruff check --no-cache app tests migrations
$OutputEncoding = [Text.UTF8Encoding]::new($false)
Get-Content -Raw -Encoding UTF8 infra/verificacion/medir_avl.py | docker run -i --rm --network none pescadirectapucusana-core-api python -
```

Los escenarios complementarios se implementan en [etapa6.py](../../infra/verificacion/etapa6.py) y [etapa7.py](../../infra/verificacion/etapa7.py). En la corrida final se dirigieron al proyecto de verificación de Etapa 8. La serie de mensajería usó además la zona referencial temporal `Zona QA` en el core aislado.
