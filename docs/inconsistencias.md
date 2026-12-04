# Inconsistencias y vacíos del DAS

## Etapa 5 · Distancia referencial y parámetros tarifarios

**Fuentes** · CU07 (tabla 38), Figura 9C y AGENTS.md §§ 2.2 y 11. La hoja de ruta anterior anticipaba un camino mínimo en Etapa 5. El alcance autorizado para esta entrega difiere los grafos y rutas a la Etapa 7.

**Resolución de alcance** · El flete estimado de Etapa 5 usa una estrategia y distancia de referencia configuradas por zona. El cálculo de rutas queda en Etapa 7.

**Dato pendiente** · El DAS no fija valores oficiales ni proporciona una lista operativa aprobada de zonas, distancias, precios de servicios o tarifas. La aplicación permite guardar borradores sin esos parámetros y exige un flete estimable para enviar. El equipo puede proporcionar los parámetros en `PEDIDOS_PARAMETROS`. El ejemplo del README ilustra el formato con valores de prueba.


## Estado al cierre de la Etapa 8

El grafo, las rutas y el flete de demostración quedaron operativos en la Etapa 7. Las tarifas y distancias siguen siendo referenciales. La Etapa 8 usa las tablas de negocio existentes para reportes y trazabilidad. La evidencia identifica la validación interna, el Outbox y las vistas UML y C4 que requieren incorporación al DAS. AMP-10 continúa pendiente.

- [Diferencias y riesgos](evidencias/riesgos-y-limitaciones.md)
- [Actualizaciones de vistas UML y C4](evidencias/decisiones-y-diagramas.md)
- [Revisión individual por requisito](evidencias/matriz-trazabilidad.md)


## Cierre documental · 03/12/2026

El equipo eligió el DAS v0.3 APA7 externo. Los números de figura de las evidencias remiten al PDF histórico v0.1. AMP-12 registra la trazabilidad sobre tablas existentes y AMP-13 la organización interna simplificada de notifications. AMP-10 sigue pendiente. [Registro de ampliaciones](ampliaciones-das.md) · [Correspondencia de figuras](diagramas/README.md)
