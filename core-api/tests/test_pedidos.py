from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from test_desembarque_integracion import avanzar, barco, turno
from test_gestion import CLAVE, ingresar, registrar

from app.composicion import preparar_servicios
from app.config import Configuracion
from app.config_pedidos import ParametrosPedidos
from app.domain.entities.lotes import Captura, EstadoLote, Inventario, LotePesca
from app.domain.entities.pedidos import EstadoPedido, SeleccionPedido
from app.domain.errores import PedidoInvalido, TransicionInvalida
from app.domain.patterns.estado_pedido import ESTADOS_PEDIDO
from app.domain.patterns.estrategia_flete import (
    FleteFijo,
    FletePorDistanciaYPeso,
    ServicioFlete,
)
from app.domain.patterns.pedido_builder import PedidoBuilder
from app.domain.structures.pila_borradores_pedido import PilaBorradoresPedido
from app.main import crear_app

RUTA = "/api/v1/pedidos"
PARAMETROS = {
    "zonas": {
        "Zona QA": {
            "estrategia": "distancia_peso",
            "distancia_km": "2.5",
            "base": "5",
            "por_km": "2",
            "por_kg": "0.5",
        }
    },
    "corte": {"Entero": "0", "Filete": "2"},
    "empaque": {"Caja": "1.50"},
    "hielo": "1.10",
}


def test_builder_strategy_y_state() -> None:
    vendedor = uuid4()
    lote = LotePesca(
        uuid4(),
        uuid4(),
        uuid4(),
        vendedor,
        Decimal("10"),
        Decimal("7.25"),
        EstadoLote.PUBLICADO,
        datetime.now(UTC),
    )
    captura = Captura(
        lote,
        Inventario(uuid4(), lote.id, Decimal("10"), Decimal(0)),
        "Caballa",
        uuid4(),
        "Mar",
        "QA",
        None,
    )
    linea = SeleccionPedido(lote.id, Decimal("2.125"), "Filete", "Caja", Decimal("0.5"))
    builder = PedidoBuilder(
        {"Filete": Decimal(2)}, {"Caja": Decimal("1.5")}, Decimal("1.10")
    )
    builder.agregar(captura, linea)
    flete = ServicioFlete(
        {
            "A": (
                Decimal(3),
                FletePorDistanciaYPeso(Decimal(4), Decimal(2), Decimal(1)),
            ),
            "B": (Decimal(0), FleteFijo(Decimal(5))),
        }
    )
    resumen = builder.construir(flete, "A")
    assert resumen.subtotal == Decimal("15.41")
    assert resumen.servicios == Decimal("4.05")
    assert resumen.costo_flete == Decimal("12.63")
    assert resumen.total == Decimal("32.09")
    assert builder.construir(flete, "B").costo_flete == 5
    assert builder.construir(flete, "desconocida").total is None
    with pytest.raises(PedidoInvalido):
        builder.agregar(captura, linea)
    with pytest.raises(PedidoInvalido):
        otro = replace(lote, id=uuid4(), pescador_id=uuid4())
        builder.agregar(replace(captura, lote=otro), replace(linea, lote_id=otro.id))
    assert (
        ESTADOS_PEDIDO[EstadoPedido.PENDIENTE].avanzar(EstadoPedido.CANCELADO)
        == EstadoPedido.CANCELADO
    )
    with pytest.raises(TransicionInvalida):
        ESTADOS_PEDIDO[EstadoPedido.PENDIENTE].avanzar(EstadoPedido.ENTREGADO)
    with pytest.raises(TransicionInvalida):
        ESTADOS_PEDIDO[EstadoPedido.EN_TRANSITO].avanzar(EstadoPedido.CANCELADO)


def test_lifo_nodos_y_cima() -> None:
    pila: PilaBorradoresPedido[int] = PilaBorradoresPedido()
    assert pila.esta_vacia()
    with pytest.raises(IndexError):
        pila.desapilar()
    for n in range(1000):
        anterior = pila.cima
        pila.apilar(n)
        assert pila.cima is not None and pila.cima.siguiente is anterior
    assert pila.longitud == 1000
    for n in reversed(range(1000)):
        assert pila.consultar_cima() == n == pila.desapilar()
    assert pila.esta_vacia()


def alta_lotes(
    cliente: TestClient,
    admin: dict[str, str],
    vendedor: dict[str, str],
    cantidad: int = 1,
) -> list[str]:
    ciclo = turno(cliente, vendedor, barco(cliente, vendedor))
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO"):
        assert avanzar(cliente, admin, ciclo["id"], estado) == 200
    especie = cliente.post(
        "/api/v1/especies",
        headers=admin,
        json={"nombre": "QA " + uuid4().hex, "categoria": "QA", "activa": True},
    ).json()
    lotes = []
    for _ in range(cantidad):
        respuesta = cliente.post(
            "/api/v1/lotes",
            headers=vendedor,
            json={
                "desembarque_id": ciclo["id"],
                "especie_id": especie["id"],
                "peso_inicial_kg": "5",
                "precio_kg": "7.25",
            },
        )
        assert respuesta.status_code == 201
        lote = respuesta.json()["lote"]["id"]
        assert (
            cliente.put(
                f"/api/v1/lotes/{lote}/estado",
                headers=vendedor,
                json={"estado": "PUBLICADO"},
            ).status_code
            == 200
        )
        lotes.append(lote)
    return lotes


def datos(lotes: list[str], cantidad: str = "3") -> dict:
    return {
        "destino": "Dirección de prueba",
        "zona": "Zona QA",
        "detalles": [
            {
                "lote_id": id,
                "cantidad_kg": cantidad,
                "tipo_corte": "Filete",
                "tipo_empaque": "Caja",
                "cantidad_hielo_kg": "0.5",
            }
            for id in lotes
        ],
    }


def estado(cliente: TestClient, id: str, actor: dict[str, str], valor: str):
    return cliente.put(f"{RUTA}/{id}/estado", headers=actor, json={"estado": valor})


@pytest.fixture
def escenario(cliente: TestClient):
    servicios = cliente.app.state.servicios
    cfg = ParametrosPedidos.model_validate(PARAMETROS)
    zona = cfg.zonas["Zona QA"]
    servicios.pedidos.flete = ServicioFlete(
        {
            "Zona QA": (
                zona.distancia_km,
                FletePorDistanciaYPeso(zona.base, zona.por_km, zona.por_kg),
            )
        }
    )
    servicios.pedidos.corte, servicios.pedidos.empaque, servicios.pedidos.hielo = (
        cfg.corte,
        cfg.empaque,
        cfg.hielo,
    )
    assert servicios.usuarios.crear_admin("Admin QA", "admin@example.org", CLAVE)
    for prefijo, rol in [
        ("pescador", "PESCADOR"),
        ("otro", "PESCADOR"),
        ("comprador", "RESTAURANTE"),
        ("ajeno", "RESTAURANTE"),
    ]:
        registrar(cliente, prefijo + "@example.org", rol)
    return [
        ingresar(cliente, u + "@example.org")
        for u in ("admin", "pescador", "otro", "comprador", "ajeno")
    ]


def test_flujo_pedidos_congelacion_saldo_y_outbox(
    cliente: TestClient, escenario
) -> None:
    admin, vendedor, otro, comprador, ajeno = escenario
    lotes = alta_lotes(cliente, admin, vendedor, 2)
    lote_ajeno = alta_lotes(cliente, admin, otro)[0]
    assert (
        cliente.post(
            RUTA, headers=comprador, json=datos([lotes[0], lote_ajeno])
        ).status_code
        == 409
    )
    assert cliente.post(RUTA, headers=admin, json=datos(lotes)).status_code == 403
    alta = cliente.post(RUTA, headers=comprador, json=datos(lotes))
    assert alta.status_code == 201, alta.text
    id = alta.json()["pedido"]["id"]
    ruta = f"{RUTA}/{id}"
    assert cliente.get(ruta, headers=ajeno).status_code == 404
    assert cliente.get(ruta, headers=vendedor).status_code == 404
    for cantidad in ("2", "1"):
        respuesta = cliente.put(
            ruta + "/borrador", headers=comprador, json=datos(lotes, cantidad)
        )
        assert respuesta.status_code == 200 and respuesta.json()["puede_deshacer"]
    deshecho = cliente.post(ruta + "/deshacer", headers=comprador)
    assert deshecho.json()["borrador"]["detalles"][0]["cantidad_kg"] == "2"
    assert (
        cliente.post(ruta + "/deshacer", headers=comprador).json()["borrador"][
            "detalles"
        ][0]["cantidad_kg"]
        == "3"
    )
    assert (
        estado(cliente, id, comprador, "PENDIENTE").json()["resumen"]["total"]
        is not None
    )
    assert estado(cliente, id, otro, "CONFIRMADO").status_code == 404
    assert estado(cliente, id, admin, "CONFIRMADO").status_code == 403
    txs = cliente.app.state.servicios.pedidos.transaccion
    with txs() as tx:
        assert (
            tx.lotes.bd.scalar(
                text("SELECT sum(cantidad_comprometida) FROM inventarios")
            )
            == 0
        )
        tx.lotes.bd.execute(text("UPDATE lotes_pesca SET precio_kg=99"))
    assert estado(cliente, id, vendedor, "CONFIRMADO").status_code == 200
    assert estado(cliente, id, vendedor, "CONFIRMADO").status_code == 200
    assert estado(cliente, id, vendedor, "EN_PREPARACION").status_code == 200
    assert estado(cliente, id, vendedor, "EN_TRANSITO").status_code == 403
    confirmado = cliente.get(ruta, headers=admin).json()
    assert confirmado["resumen"]["detalles"][0]["precio_unitario"] == "7.25"
    with txs() as tx:
        assert (
            tx.lotes.bd.scalar(
                text("SELECT sum(cantidad_comprometida) FROM inventarios")
            )
            == 6
        )
        assert (
            tx.lotes.bd.scalar(text("SELECT sum(cantidad_fisica) FROM inventarios"))
            == 15
        )
    assert estado(cliente, id, comprador, "CANCELADO").status_code == 200
    assert estado(cliente, id, comprador, "CANCELADO").status_code == 200
    with txs() as tx:
        assert (
            tx.lotes.bd.scalar(
                text("SELECT sum(cantidad_comprometida) FROM inventarios")
            )
            == 0
        )
        assert (
            tx.lotes.bd.scalar(
                text(
                    "SELECT count(*) FROM movimientos_inventario WHERE pedido_id IS NOT NULL"
                )
            )
            == 4
        )
        assert (
            tx.lotes.bd.scalar(
                text(
                    "SELECT count(*) FROM registros_outbox WHERE contenido->>'tipo'='pedido.estado_actualizado' AND NOT publicado"
                )
            )
            == 4
        )
    assert [
        h["estado"] for h in cliente.get(ruta, headers=comprador).json()["historial"]
    ] == [
        "PENDIENTE",
        "CONFIRMADO",
        "EN_PREPARACION",
        "CANCELADO",
    ]
    assert cliente.delete(ruta, headers=comprador).status_code == 409


def test_cancelar_pendiente_y_borrar_borrador(cliente: TestClient, escenario) -> None:
    admin, vendedor, _, comprador, _ = escenario
    lote = alta_lotes(cliente, admin, vendedor)[0]
    id = cliente.post(RUTA, headers=comprador, json=datos([lote])).json()["pedido"][
        "id"
    ]
    assert estado(cliente, id, comprador, "PENDIENTE").status_code == 200
    assert estado(cliente, id, comprador, "CANCELADO").status_code == 200
    txs = cliente.app.state.servicios.pedidos.transaccion
    with txs() as tx:
        assert (
            tx.lotes.bd.scalar(
                text(
                    "SELECT count(*) FROM movimientos_inventario WHERE pedido_id IS NOT NULL"
                )
            )
            == 0
        )
    borrador = cliente.post(RUTA, headers=comprador, json={}).json()["pedido"]["id"]
    assert estado(cliente, borrador, comprador, "PENDIENTE").status_code == 409
    assert cliente.delete(f"{RUTA}/{borrador}", headers=comprador).status_code == 204
    assert cliente.get(f"{RUTA}/{borrador}", headers=comprador).status_code == 404


def test_confirmacion_revierte_si_falla_outbox(
    cliente: TestClient, escenario, monkeypatch
) -> None:
    from app.infrastructure.repositories.lotes import LotesSQL

    admin, vendedor, _, comprador, _ = escenario
    lote = alta_lotes(cliente, admin, vendedor)[0]
    id = cliente.post(RUTA, headers=comprador, json=datos([lote])).json()["pedido"][
        "id"
    ]
    assert estado(cliente, id, comprador, "PENDIENTE").status_code == 200
    original = LotesSQL.registrar_evento

    def fallar(self, evento, contenido):
        original(self, evento, contenido)
        self.bd.flush()
        raise RuntimeError("Fallo simulado al guardar Outbox")

    with monkeypatch.context() as cambios:
        cambios.setattr(LotesSQL, "registrar_evento", fallar)
        assert estado(cliente, id, vendedor, "CONFIRMADO").status_code == 500
    vista = cliente.get(f"{RUTA}/{id}", headers=comprador).json()
    assert vista["pedido"]["estado"] == "PENDIENTE"
    assert [h["estado"] for h in vista["historial"]] == ["PENDIENTE"]
    with cliente.app.state.servicios.pedidos.transaccion() as tx:
        assert (
            tx.lotes.bd.scalar(
                text("SELECT sum(cantidad_comprometida) FROM inventarios")
            )
            == 0
        )
        assert (
            tx.lotes.bd.scalar(
                text(
                    "SELECT count(*) FROM movimientos_inventario WHERE pedido_id IS NOT NULL"
                )
            )
            == 0
        )
        assert (
            tx.lotes.bd.scalar(
                text(
                    "SELECT count(*) FROM registros_outbox WHERE contenido->>'tipo'='pedido.estado_actualizado'"
                )
            )
            == 1
        )


def test_concurrencia_sin_sobreventa(config: Configuracion, motor: Engine) -> None:
    config = config.model_copy(
        update={"pedidos_parametros": ParametrosPedidos.model_validate(PARAMETROS)}
    )
    servicios = preparar_servicios(config, motor)
    correos = [f"{uuid4()}@example.org" for _ in range(4)]
    lote = None
    try:
        with TestClient(crear_app(config, motor)) as cliente:
            assert servicios.usuarios.crear_admin("Admin", correos[0], CLAVE)
            for correo, rol in zip(
                correos[1:], ("PESCADOR", "RESTAURANTE", "RESTAURANTE"), strict=True
            ):
                registrar(cliente, correo, rol)
            admin, vendedor, *compradores = [ingresar(cliente, c) for c in correos]
            lote = alta_lotes(cliente, admin, vendedor)[0]
            ordenes = []
            for comprador in compradores:
                pedido = cliente.post(RUTA, headers=comprador, json=datos([lote], "5"))
                assert pedido.status_code == 201
                id = pedido.json()["pedido"]["id"]
                assert estado(cliente, id, comprador, "PENDIENTE").status_code == 200
                ordenes.append(id)
            barrera = Barrier(2)

            def aceptar(id: str) -> int:
                barrera.wait(timeout=5)
                return estado(cliente, id, vendedor, "CONFIRMADO").status_code

            with ThreadPoolExecutor(max_workers=2) as pool:
                assert sorted(pool.map(aceptar, ordenes)) == [200, 409]
            ganador = next(
                i
                for i, id in enumerate(ordenes)
                if cliente.get(f"{RUTA}/{id}", headers=admin).json()["pedido"]["estado"]
                == "CONFIRMADO"
            )
            assert (
                estado(
                    cliente, ordenes[ganador], compradores[ganador], "CANCELADO"
                ).status_code
                == 200
            )
            assert (
                estado(
                    cliente, ordenes[1 - ganador], vendedor, "CONFIRMADO"
                ).status_code
                == 200
            )
    finally:
        with motor.begin() as cn:
            ids = list(
                cn.execute(
                    text("SELECT id FROM usuarios WHERE correo = ANY(:correos)"),
                    {"correos": correos},
                ).scalars()
            )
            if ids:
                especie = cn.scalar(
                    text("SELECT especie_id FROM lotes_pesca WHERE id=:lote"),
                    {"lote": lote},
                )
                reemplazos = {"ids": ids, "lote": lote, "especie": especie}
                for sql in (
                    "DELETE FROM registros_outbox WHERE contenido->'datos'->>'pescador_id' IN (SELECT id::text FROM usuarios WHERE id=ANY(:ids))",
                    "DELETE FROM registros_auditoria WHERE usuario_id=ANY(:ids)",
                    "DELETE FROM movimientos_inventario WHERE inventario_id IN (SELECT id FROM inventarios WHERE lote_id=:lote)",
                    "DELETE FROM historial_pedido WHERE pedido_id IN (SELECT id FROM pedidos WHERE comprador_id=ANY(:ids))",
                    "DELETE FROM detalles_pedido WHERE pedido_id IN (SELECT id FROM pedidos WHERE comprador_id=ANY(:ids))",
                    "DELETE FROM cambios_borrador WHERE pedido_id IN (SELECT id FROM pedidos WHERE comprador_id=ANY(:ids))",
                    "WITH eliminados AS (DELETE FROM pedidos WHERE comprador_id=ANY(:ids) RETURNING destino_id) DELETE FROM destinos_logisticos WHERE id IN (SELECT destino_id FROM eliminados)",
                    "DELETE FROM inventarios WHERE lote_id=:lote",
                    "DELETE FROM lotes_pesca WHERE id=:lote",
                    "DELETE FROM especies WHERE id=:especie",
                    "DELETE FROM turnos_desembarque WHERE embarcacion_id IN (SELECT id FROM embarcaciones WHERE pescador_id=ANY(:ids))",
                    "DELETE FROM embarcaciones WHERE pescador_id=ANY(:ids)",
                    "DELETE FROM sesiones WHERE usuario_id=ANY(:ids)",
                    "DELETE FROM usuarios WHERE id=ANY(:ids)",
                ):
                    cn.execute(text(sql), reemplazos)
