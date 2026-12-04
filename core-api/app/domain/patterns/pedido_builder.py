from decimal import Decimal
from uuid import UUID

from app.domain.entities.lotes import Captura
from app.domain.entities.pedidos import (
    DetallePedido,
    ResumenPedido,
    SeleccionPedido,
    moneda,
)
from app.domain.errores import PedidoInvalido
from app.domain.patterns.estrategia_flete import ServicioFlete


class PedidoBuilder:
    def __init__(
        self,
        corte: dict[str, Decimal],
        empaque: dict[str, Decimal],
        hielo: Decimal | None,
    ) -> None:
        self.corte = corte
        self.empaque = empaque
        self.hielo = hielo
        self.pescador: UUID | None = None
        self.detalles: list[DetallePedido] = []
        self.lotes: set[UUID] = set()

    def agregar(self, captura: Captura, seleccion: SeleccionPedido) -> "PedidoBuilder":
        lote = captura.lote
        if self.pescador is not None and self.pescador != lote.pescador_id:
            raise PedidoInvalido("Un pedido solo puede contener lotes de un pescador.")
        if lote.id in self.lotes or seleccion.lote_id != lote.id:
            raise PedidoInvalido("Cada lote debe aparecer una sola vez.")
        if not seleccion.cantidad_kg.is_finite() or seleccion.cantidad_kg <= 0:
            raise PedidoInvalido("La cantidad solicitada debe ser positiva.")
        if (
            not seleccion.cantidad_hielo_kg.is_finite()
            or seleccion.cantidad_hielo_kg < 0
        ):
            raise PedidoInvalido("La cantidad de hielo debe ser válida.")
        if (
            seleccion.tipo_corte not in self.corte
            or seleccion.tipo_empaque not in self.empaque
        ):
            raise PedidoInvalido("El corte o empaque seleccionado no está disponible.")
        if self.hielo is None and seleccion.cantidad_hielo_kg > 0:
            raise PedidoInvalido("El servicio de hielo aún no está tarifado.")
        costo = moneda(
            self.corte[seleccion.tipo_corte]
            + self.empaque[seleccion.tipo_empaque]
            + (self.hielo or Decimal(0)) * seleccion.cantidad_hielo_kg
        )
        if costo > Decimal("9999999999.99"):
            raise PedidoInvalido(
                "Los servicios adicionales exceden el importe permitido."
            )
        self.pescador = lote.pescador_id
        self.lotes.add(lote.id)
        self.detalles.append(
            DetallePedido(seleccion, captura.especie, lote.precio_kg, costo)
        )
        return self

    def construir(
        self, flete: ServicioFlete, zona: str, distancia_ruta: Decimal | None = None
    ) -> ResumenPedido:
        peso = sum(
            (
                d.seleccion.cantidad_kg + d.seleccion.cantidad_hielo_kg
                for d in self.detalles
            ),
            Decimal(0),
        )
        return ResumenPedido(
            list(self.detalles),
            flete.estimar(zona, peso, distancia_ruta) if peso else None,
        )
