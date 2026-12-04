from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from test_desembarque_integracion import avanzar, barco, turno
from test_gestion import CLAVE, ingresar, registrar

from app.domain.entities.lotes import EstadoLote, OfertaCatalogo
from app.domain.errores import CantidadInvalida, TransicionInvalida
from app.domain.patterns.lote_pesca_factory import LotePescaFactory
from app.domain.structures.indice_catalogo_avl import IndiceCatalogoAVL, NodoAVL

LOTES = "/api/v1/lotes"
CAT = "/api/v1/catalogo"
ESP = "/api/v1/especies"


@pytest.mark.parametrize(
    "precios", [(1, 2, 3), (3, 2, 1), (3, 1, 2), (1, 3, 2), tuple(range(500))]
)
def test_avl_balance_orden_y_rango(precios: tuple[int, ...]) -> None:
    indice = IndiceCatalogoAVL()
    for n, precio in enumerate(precios):
        indice.insertar(
            OfertaCatalogo(
                UUID(int=n), "Caballa", "Mar", Decimal(precio), Decimal("2.1"), None
            )
        )

    def altura(nodo: NodoAVL | None) -> int:
        if nodo is None:
            return 0
        izq, der = altura(nodo.izquierda), altura(nodo.derecha)
        assert abs(izq - der) <= 1 and nodo.altura == 1 + max(izq, der)
        return nodo.altura

    altura(indice.raiz)
    assert [o.precio_kg for o in indice.buscar()] == sorted(precios)
    assert [o.precio_kg for o in indice.buscar(Decimal(1), Decimal(2))] == [1, 2]
    indice.insertar(
        OfertaCatalogo(uuid4(), "Otra", "Mar", Decimal(2), Decimal("2.1"), None)
    )
    assert len(list(indice.buscar(Decimal(2), Decimal(2)))) == 2


def test_fabrica_y_estados() -> None:
    fabrica = LotePescaFactory()
    ids = uuid4(), uuid4(), uuid4()
    lote, saldo = fabrica.registrar(*ids, Decimal("4.125"), Decimal("6.30"))
    assert (lote.desembarque_id, lote.especie_id, lote.pescador_id) == ids
    assert saldo.lote_id == lote.id and saldo.cantidad_disponible == Decimal("4.125")
    assert lote.estado == EstadoLote.REGISTRADO
    lote.validar_transicion(EstadoLote.PUBLICADO)
    with pytest.raises(TransicionInvalida):
        lote.validar_transicion(EstadoLote.AGOTADO)
    with pytest.raises(CantidadInvalida):
        fabrica.registrar(*ids, Decimal(0), Decimal(1))


@pytest.fixture
def escenario(cliente: TestClient):
    servicios = cliente.app.state.servicios
    assert servicios.usuarios.crear_admin("Administrador", "admin@example.org", CLAVE)
    admin = ingresar(cliente, "admin@example.org")
    for correo, rol in [
        ("uno@example.org", "PESCADOR"),
        ("dos@example.org", "PESCADOR"),
        ("rest@example.org", "RESTAURANTE"),
    ]:
        registrar(cliente, correo, rol)
    uno, dos, rest = [
        ingresar(cliente, c)
        for c in ("uno@example.org", "dos@example.org", "rest@example.org")
    ]
    ciclo = turno(cliente, uno, barco(cliente, uno))
    especie = cliente.post(
        ESP,
        headers=admin,
        json={"nombre": "Caballa", "categoria": "Mar", "activa": True},
    )
    assert especie.status_code == 201
    datos = {
        "desembarque_id": ciclo["id"],
        "especie_id": especie.json()["id"],
        "peso_inicial_kg": "5.125",
        "precio_kg": "12.40",
    }
    return admin, uno, dos, rest, datos


def completar(
    cliente: TestClient, admin: dict[str, str], datos: dict[str, str]
) -> None:
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO"):
        assert avanzar(cliente, admin, datos["desembarque_id"], estado) == 200


def test_registro_inventario_catalogo_y_outbox(cliente: TestClient, escenario) -> None:
    admin, uno, dos, rest, datos = escenario
    assert cliente.post(LOTES, headers=uno, json=datos).status_code == 409
    assert cliente.post(LOTES, headers=dos, json=datos).status_code == 404
    assert cliente.post(LOTES, headers=rest, json=datos).status_code == 403
    completar(cliente, admin, datos)
    assert cliente.get(LOTES + "/especies", headers=uno).json()["total"] == 1
    assert (
        cliente.get(
            "/api/v1/turnos-desembarque", params={"vista": "completados"}, headers=uno
        ).json()["total"]
        == 1
    )
    assert (
        cliente.post(
            LOTES, headers=uno, json={**datos, "precio_kg": "12.401"}
        ).status_code
        == 422
    )
    alta = cliente.post(LOTES, headers=uno, json=datos)
    assert alta.status_code == 201, alta.text
    captura = alta.json()
    assert captura["inventario"]["cantidad_disponible"] == "5.125"
    assert captura["matricula"] and captura["fecha_desembarque"]
    ruta = LOTES + "/" + captura["lote"]["id"]
    assert cliente.get(LOTES, headers=dos).json()["total"] == 0
    assert cliente.get(LOTES, headers=admin).json()["total"] == 1
    assert cliente.get(LOTES, headers=rest).status_code == 403
    assert cliente.get(ruta + "/movimientos", headers=dos).status_code == 404
    assert cliente.get(CAT, headers=rest).json()["total"] == 0
    correlacion = str(uuid4())
    assert (
        cliente.put(
            ruta + "/estado",
            headers={**uno, "X-Correlacion-Id": correlacion},
            json={"estado": "PUBLICADO"},
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 200
    )
    txs = cliente.app.state.servicios.lotes.transaccion
    with txs() as tx:
        evento = tx.lotes.bd.execute(
            text("SELECT evento_id, contenido, publicado FROM registros_outbox")
        ).one()
        assert (
            evento.publicado is False and evento.contenido["tipo"] == "lote.publicado"
        )
        assert str(evento.evento_id) == evento.contenido["evento_id"]
        assert evento.contenido["correlacion_id"] == correlacion
    assert (
        cliente.get(
            CAT,
            headers=rest,
            params={"especie": "CAB", "precio_maximo": "13", "disponible_minimo": "5"},
        ).json()["total"]
        == 1
    )
    assert cliente.get(CAT, headers=rest, params={"busqueda": captura["lote"]["id"]}).json()["total"] == 1
    assert (
        cliente.get(CAT, headers=rest, params={"precio_maximo": "12"}).json()["total"]
        == 0
    )
    assert (
        cliente.get(
            CAT, headers=rest, params={"precio_minimo": "13", "precio_maximo": "12"}
        ).status_code
        == 422
    )
    assert (
        cliente.post(
            ruta + "/ajustes",
            headers=admin,
            json={"tipo": "AJUSTE_SALIDA", "cantidad": "1"},
        ).status_code
        == 403
    )
    assert (
        cliente.post(
            ruta + "/ajustes",
            headers=uno,
            json={"tipo": "AJUSTE_SALIDA", "cantidad": "6"},
        ).status_code
        == 409
    )
    with txs() as tx:
        tx.lotes.bd.execute(text("UPDATE inventarios SET cantidad_comprometida = 2"))
    assert (
        cliente.post(
            ruta + "/ajustes",
            headers=uno,
            json={"tipo": "AJUSTE_SALIDA", "cantidad": "4"},
        ).status_code
        == 409
    )
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "RETIRADO"}
        ).status_code
        == 409
    )
    with pytest.raises(IntegrityError), txs() as tx:
        tx.lotes.bd.execute(text("UPDATE inventarios SET cantidad_fisica = -1"))
    with txs() as tx:
        tx.lotes.bd.execute(text("UPDATE inventarios SET cantidad_comprometida = 0"))
    ajuste = cliente.post(
        ruta + "/ajustes",
        headers=uno,
        json={"tipo": "AJUSTE_SALIDA", "cantidad": "5.125"},
    )
    assert ajuste.json()["lote"]["estado"] == "AGOTADO"
    assert cliente.get(CAT, headers=rest).json()["total"] == 0
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 409
    )
    assert (
        cliente.post(
            ruta + "/ajustes",
            headers=uno,
            json={"tipo": "AJUSTE_ENTRADA", "cantidad": "1"},
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "RETIRADO"}
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 409
    )
    assert cliente.get(ruta + "/movimientos", headers=admin).json()["total"] == 3


def test_revalidacion_de_restricciones_y_rollback_outbox(
    cliente: TestClient, escenario, monkeypatch
) -> None:
    admin, uno, _, rest, datos = escenario
    completar(cliente, admin, datos)
    alta = cliente.post(LOTES, headers=uno, json=datos)
    assert alta.status_code == 201, alta.text
    ruta = LOTES + "/" + alta.json()["lote"]["id"]
    hoy = datetime.now(ZoneInfo("America/Lima")).date().isoformat()
    r = cliente.post(
        ESP + "/" + datos["especie_id"] + "/restricciones",
        headers=admin,
        json={"fecha_inicio": hoy, "fecha_fin": hoy, "motivo": "Prueba aislada"},
    )
    assert r.status_code == 201
    assert cliente.post(LOTES, headers=uno, json=datos).status_code == 409
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 409
    )
    assert (
        cliente.put(
            ESP + "/" + datos["especie_id"] + "/restricciones/" + r.json()["id"],
            headers=admin,
            json={
                "fecha_inicio": "2000-01-01",
                "fecha_fin": "2000-01-01",
                "motivo": "Prueba histórica",
            },
        ).status_code
        == 200
    )
    from app.infrastructure.repositories.lotes import LotesSQL

    guardar = LotesSQL.guardar

    def fallar(self, lote, inventario):
        guardar(self, lote, inventario)
        self.bd.flush()
        raise RuntimeError("Fallo de prueba")

    with monkeypatch.context() as cambios:
        cambios.setattr(LotesSQL, "guardar", fallar)
        assert (
            cliente.put(
                ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
            ).status_code
            == 500
        )
    with cliente.app.state.servicios.lotes.transaccion() as tx:
        assert tx.lotes.bd.scalar(text("SELECT count(*) FROM registros_outbox")) == 0
    assert cliente.get(CAT, headers=rest).json()["total"] == 0
    assert (
        cliente.put(
            ruta + "/estado", headers=uno, json={"estado": "PUBLICADO"}
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ESP + "/" + datos["especie_id"],
            headers=admin,
            json={"nombre": "Caballa", "categoria": "Mar", "activa": False},
        ).status_code
        == 200
    )
    assert cliente.get(CAT, headers=rest).json()["total"] == 0
