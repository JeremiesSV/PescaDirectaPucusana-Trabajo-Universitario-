from typing import Any
from uuid import UUID

from sqlalchemy import Select, String, cast, exists, func, or_, select
from sqlalchemy.orm import Session

from app.domain.entities.usuario import RolUsuario as Rol
from app.domain.entities.usuario import Usuario
from app.domain.errores import RecursoInexistente
from app.domain.interfaces.reportes import Fila, FiltrosReporte, Reporte, Seccion
from app.infrastructure.database.modelos import (
    DetallePedidoORM as D,
)
from app.infrastructure.database.modelos import (
    EmbarcacionORM as E,
)
from app.infrastructure.database.modelos import (
    EspecieORM as S,
)
from app.infrastructure.database.modelos import (
    HistorialPedidoORM as H,
)
from app.infrastructure.database.modelos import (
    InventarioORM as I,
)
from app.infrastructure.database.modelos import (
    LoteORM as L,
)
from app.infrastructure.database.modelos import (
    MovimientoInventarioORM as M,
)
from app.infrastructure.database.modelos import (
    PedidoORM as P,
)
from app.infrastructure.database.modelos import (
    RegistroAuditoriaORM as A,
)
from app.infrastructure.database.modelos import (
    TurnoORM as T,
)
from app.infrastructure.database.modelos_logistica import DespachoORM as X


def _pedidos_actor(consulta: Select[Any], actor: Usuario) -> Select[Any]:
    consulta = consulta.where(P.estado != "BORRADOR")
    if actor.rol == Rol.RESTAURANTE:
        return consulta.where(P.comprador_id == actor.id)
    if actor.rol == Rol.PESCADOR:
        return consulta.where(P.pescador_id == actor.id)
    return consulta


def _importe() -> Any:
    subtotal = select(
        func.sum(func.round(D.cantidad_kg * D.precio_unitario, 2) + D.costo_adicional)
    )
    return subtotal.where(D.pedido_id == P.id).correlate(P).scalar_subquery()


class ReportesSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def _filas(self, consulta: Select[Any]) -> list[Fila]:
        return [dict(fila) for fila in self.bd.execute(consulta).mappings()]

    def consultar(
        self, actor: Usuario, seccion: Seccion, filtros: FiltrosReporte
    ) -> Reporte:
        if seccion in ("capturas", "inventario"):
            consulta = (
                select(
                    L.id,
                    L.fecha_registro.label("fecha"),
                    L.estado,
                    S.nombre.label("grupo"),
                    E.nombre.label("embarcacion"),
                    L.peso_inicial_kg.label("capturado_kg"),
                    I.cantidad_fisica.label("fisico_kg"),
                    I.cantidad_comprometida.label("comprometido_kg"),
                    (I.cantidad_fisica - I.cantidad_comprometida).label(
                        "disponible_kg"
                    ),
                )
                .select_from(L)
                .join(S, S.id == L.especie_id)
                .join(T, T.id == L.desembarque_id)
                .join(E, E.id == T.embarcacion_id)
                .join(I, I.lote_id == L.id)
            )
            if actor.rol == Rol.PESCADOR:
                consulta = consulta.where(L.pescador_id == actor.id)
            fecha, estado = L.fecha_registro, L.estado
            if filtros.busqueda:
                consulta = consulta.where(
                    or_(
                        S.nombre.icontains(filtros.busqueda, autoescape=True),
                        E.nombre.icontains(filtros.busqueda, autoescape=True),
                        E.matricula.icontains(filtros.busqueda, autoescape=True),
                    )
                )
            if filtros.especie:
                consulta = consulta.where(L.especie_id == filtros.especie)
            metricas = (
                ("capturado_kg",)
                if seccion == "capturas"
                else ("fisico_kg", "comprometido_kg", "disponible_kg")
            )
        else:
            fecha = P.fecha_creacion
            estado = P.estado
            consulta = _pedidos_actor(
                select(
                    P.id,
                    fecha.label("fecha"),
                    P.estado,
                    P.estado.label("grupo"),
                    (_importe() + P.costo_flete).label("importe"),
                ).select_from(P),
                actor,
            )
            if seccion == "ventas":
                fecha = X.fecha_entrega
                consulta = (
                    consulta.join(X, X.pedido_id == P.id)
                    .where(P.estado == "ENTREGADO")
                    .with_only_columns(
                        P.id,
                        fecha.label("fecha"),
                        P.estado,
                        P.estado.label("grupo"),
                        (_importe() + P.costo_flete).label("importe"),
                    )
                )
            if filtros.especie:
                consulta = consulta.where(
                    exists(
                        select(D.id)
                        .join(L, L.id == D.lote_id)
                        .where(D.pedido_id == P.id, L.especie_id == filtros.especie)
                    )
                )
            if filtros.busqueda:
                consulta = consulta.where(
                    cast(P.id, String).icontains(filtros.busqueda, autoescape=True)
                )
            metricas = ("importe",) if seccion == "ventas" else ()
        if filtros.desde:
            consulta = consulta.where(fecha >= filtros.desde)
        if filtros.hasta:
            consulta = consulta.where(fecha < filtros.hasta)
        if filtros.estado:
            consulta = consulta.where(estado == filtros.estado)

        base = consulta.subquery()
        indicadores = dict(
            self.bd.execute(
                select(
                    func.count().label("registros"),
                    *(func.coalesce(func.sum(base.c[n]), 0).label(n) for n in metricas),
                ).select_from(base)
            )
            .mappings()
            .one()
        )
        cantidad = func.count().label("cantidad")
        grupos = self._filas(
            select(base.c.grupo, cantidad)
            .group_by(base.c.grupo)
            .order_by(cantidad.desc(), base.c.grupo)
            .limit(12)
        )
        items = self._filas(
            select(base)
            .order_by(base.c.fecha.desc(), base.c.id)
            .offset((filtros.pagina - 1) * filtros.tamano)
            .limit(filtros.tamano)
        )
        if seccion == "capturas":
            for fila in items:
                for clave in ("fisico_kg", "comprometido_kg", "disponible_kg"):
                    fila.pop(clave)
        return Reporte(
            items,
            int(indicadores["registros"]),
            indicadores,
            grupos,
            filtros.pagina,
            filtros.tamano,
        )

    def traza_lote(
        self, actor: Usuario, id: UUID, pedido: UUID | None
    ) -> dict[str, object]:
        consulta = (
            select(
                L.id,
                L.estado,
                L.fecha_registro,
                L.peso_inicial_kg,
                S.nombre.label("especie"),
                E.id.label("embarcacion_id"),
                E.nombre.label("embarcacion"),
                E.matricula,
                T.id.label("desembarque_id"),
                T.estado.label("estado_desembarque"),
                T.fecha_solicitud,
                T.fecha_inicio,
                T.fecha_fin,
                I.id.label("inventario_id"),
            )
            .select_from(L)
            .join(S, S.id == L.especie_id)
            .join(T, T.id == L.desembarque_id)
            .join(E, E.id == T.embarcacion_id)
            .join(I, I.lote_id == L.id)
            .where(L.id == id)
        )
        if actor.rol == Rol.PESCADOR:
            consulta = consulta.where(L.pescador_id == actor.id)
        if actor.rol == Rol.RESTAURANTE:
            consulta = consulta.where(
                exists(
                    select(D.id)
                    .join(P, P.id == D.pedido_id)
                    .where(
                        D.lote_id == L.id,
                        P.id == pedido,
                        P.comprador_id == actor.id,
                        exists(
                            select(H.id)
                            .where(H.pedido_id == P.id, H.estado == "CONFIRMADO")
                            .correlate(P)
                        ),
                    )
                )
            )
        lote = self.bd.execute(consulta).mappings().one_or_none()
        if lote is None:
            raise RecursoInexistente

        movimientos = select(M.id, M.pedido_id, M.tipo, M.cantidad, M.fecha).where(
            M.inventario_id == lote["inventario_id"]
        )
        operaciones = _pedidos_actor(
            select(
                P.id,
                P.estado,
                P.fecha_creacion,
                D.cantidad_kg,
                D.precio_unitario,
            )
            .join(D, D.pedido_id == P.id)
            .where(D.lote_id == id),
            actor,
        )
        if pedido is not None:
            movimientos = movimientos.where(M.pedido_id == pedido)
            operaciones = operaciones.where(P.id == pedido)
        datos = {
            clave: valor for clave, valor in lote.items() if clave != "inventario_id"
        }
        respuesta: dict[str, object] = {
            "origen": datos,
            "movimientos": self._filas(movimientos.order_by(M.fecha, M.id)),
            "operaciones": self._filas(operaciones.order_by(P.fecha_creacion, P.id)),
        }
        if actor.rol == Rol.ADMINISTRADOR:
            ids_pedidos = select(D.pedido_id).where(D.lote_id == id)
            respuesta["auditoria"] = self._filas(
                select(
                    A.id,
                    A.accion,
                    A.tipo_entidad,
                    A.entidad_id,
                    A.usuario_id,
                    A.fecha,
                    A.descripcion,
                )
                .where(
                    or_(
                        A.entidad_id.in_(
                            (id, lote["desembarque_id"], lote["embarcacion_id"])
                        ),
                        A.entidad_id.in_(ids_pedidos),
                    )
                )
                .order_by(A.fecha, A.id)
            )
        return respuesta

    def traza_pedido(self, actor: Usuario, id: UUID) -> dict[str, object]:
        pedido = (
            self.bd.execute(
                _pedidos_actor(
                    select(
                        P.id,
                        P.estado,
                        P.fecha_creacion,
                        (_importe() + P.costo_flete).label("importe"),
                    ).where(P.id == id),
                    actor,
                )
            )
            .mappings()
            .one_or_none()
        )
        if pedido is None:
            raise RecursoInexistente
        historial = self._filas(
            select(H.estado, H.fecha).where(H.pedido_id == id).order_by(H.fecha, H.id)
        )
        lotes = self.bd.scalars(
            select(D.lote_id).where(D.pedido_id == id).order_by(D.lote_id)
        )
        compra_confirmada = any(
            evento["estado"] == "CONFIRMADO" for evento in historial
        )
        trazas = (
            [self.traza_lote(actor, lote, id) for lote in lotes]
            if actor.rol != Rol.RESTAURANTE or compra_confirmada
            else []
        )
        return {"pedido": dict(pedido), "historial": historial, "lotes": trazas}
