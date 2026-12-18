from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from test_gestion import CLAVE, ingresar, registrar
from test_pedidos import RUTA, alta_lotes, datos, estado

from app.domain.patterns.estrategia_flete import FleteFijo, ServicioFlete


@pytest.mark.parametrize(
    "metodo", ["YAPE", "PLIN", "TRANSFERENCIA_BANCARIA", "EFECTIVO_CONTRA_ENTREGA"]
)
def test_pago_manual_rol_propiedad_y_total_acordado(
    cliente: TestClient, metodo: str
) -> None:
    servicios = cliente.app.state.servicios
    assert servicios.usuarios.crear_admin("Admin QA", "pagos-admin@example.org", CLAVE)
    admin = ingresar(cliente, "pagos-admin@example.org")
    actores = [
        ingresar(cliente, registrar(cliente, f"{nombre}@example.org", rol)["correo"])
        for nombre, rol in (
            ("pagos-vendedor", "PESCADOR"),
            ("pagos-otro", "PESCADOR"),
            ("pagos-comprador", "RESTAURANTE"),
            ("pagos-ajeno", "RESTAURANTE"),
        )
    ]
    vendedor, otro, comprador, ajeno = actores
    servicio = servicios.pedidos
    servicio.flete = ServicioFlete(
        {"Lima Sur": (Decimal(0), FleteFijo(Decimal("5.25")))}
    )
    servicio.corte = {"Filete": Decimal("0.16")}
    servicio.empaque = {"Caja": Decimal("0.08")}
    servicio.hielo = Decimal("0.18")
    entrada = {
        **datos(alta_lotes(cliente, admin, vendedor), "1.375"),
        "zona": "Lima Sur",
    }
    creado = cliente.post(RUTA, headers=comprador, json=entrada)
    assert creado.status_code == 201
    id = creado.json()["pedido"]["id"]
    ruta = f"{RUTA}/{id}/pago"

    def declarar(actor: dict[str, str], **campos: str):
        return cliente.post(ruta, headers=actor, json={"metodo": metodo, **campos})

    def confirmar(actor: dict[str, str]):
        return cliente.post(ruta + "/confirmar", headers=actor)

    assert declarar(comprador).status_code == 409
    assert confirmar(vendedor).status_code == 404
    for destino, actor in (
        ("PENDIENTE", comprador),
        ("CONFIRMADO", vendedor),
        ("EN_PREPARACION", vendedor),
        ("EN_TRANSITO", admin),
        ("ENTREGADO", admin),
    ):
        respuesta = estado(cliente, id, actor, destino)
        assert respuesta.status_code == 200, respuesta.text
        if destino == "PENDIENTE":
            assert confirmar(vendedor).status_code == 409
            assert declarar(comprador).status_code == 409
    acordado = Decimal(respuesta.json()["resumen"]["total"])
    servicio.flete = ServicioFlete({})
    servicio.corte = {"Filete": Decimal("900")}

    assert cliente.get(ruta).status_code == 401
    assert cliente.get(ruta, headers=ajeno).status_code == 404
    pendiente = cliente.get(ruta, headers=admin).json()
    assert pendiente["estado"] == "PENDIENTE"
    assert Decimal(pendiente["importe"]) == acordado
    assert declarar(comprador, importe="0.01").status_code == 422
    assert declarar(comprador, metodo="TARJETA").status_code == 422
    assert declarar(ajeno).status_code == 404
    assert declarar(admin).status_code == 403
    assert declarar(vendedor).status_code == 403
    assert confirmar(vendedor).status_code == 409

    alta = declarar(comprador)
    assert alta.status_code == 201, alta.text
    assert alta.json()["estado"] == "POR_CONFIRMAR"
    assert alta.json()["metodo"] == metodo
    assert isinstance(alta.json()["importe"], str)
    assert Decimal(alta.json()["importe"]) == acordado
    assert declarar(comprador, metodo="YAPE").status_code == 409
    assert confirmar(admin).status_code == 403
    assert confirmar(comprador).status_code == 403
    assert confirmar(otro).status_code == 404
    confirmado = confirmar(vendedor)
    assert confirmado.status_code == 200
    assert confirmado.json()["estado"] == "CONFIRMADO"
    assert confirmar(vendedor).status_code == 409
    assert cliente.get(ruta, headers=admin).json() == confirmado.json()
    assert Decimal(confirmado.json()["importe"]) == acordado
    assert (
        cliente.get(f"{RUTA}/{id}", headers=comprador).json()["pedido"]["estado"]
        == "ENTREGADO"
    )
    auditoria = cliente.get("/api/v1/administracion/auditoria", headers=admin).json()[
        "items"
    ]
    assert {a["accion"] for a in auditoria if a["tipo_entidad"] == "PAGO"} == {
        "PAGO_REGISTRADO",
        "PAGO_CONFIRMADO",
    }
