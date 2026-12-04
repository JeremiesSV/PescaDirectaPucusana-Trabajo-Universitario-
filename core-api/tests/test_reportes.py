from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from test_gestion import CLAVE, ingresar, registrar
from test_pedidos import alta_lotes


def test_reportes_delimitan_rol_fechas_y_existencias(cliente: TestClient) -> None:
    assert cliente.app.state.servicios.usuarios.crear_admin(
        "Administrador de pruebas", "reportes-admin@example.org", CLAVE
    )
    admin = ingresar(cliente, "reportes-admin@example.org")
    pescador = ingresar(cliente, registrar(cliente, "reportes-p@example.org")["correo"])
    ajeno = ingresar(cliente, registrar(cliente, "reportes-a@example.org")["correo"])
    comprador = ingresar(
        cliente, registrar(cliente, "reportes-r@example.org", "RESTAURANTE")["correo"]
    )
    lotes = alta_lotes(cliente, admin, pescador, 2)
    ruta = "/api/v1/reportes/"
    assert cliente.get(ruta + "capturas").status_code == 401
    assert cliente.get(ruta + "inventario", headers=comprador).status_code == 403
    assert (
        cliente.get(
            ruta + "capturas?desde=2027-01-03&hasta=2027-01-02", headers=pescador
        ).status_code
        == 409
    )
    assert (
        cliente.get(ruta + "inventario?estado=ENTREGADO", headers=pescador).status_code
        == 409
    )
    respuesta = cliente.get(ruta + "capturas?tamano=1", headers=pescador)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total"] == 2
    assert datos["grupos"][0]["cantidad"] == 2
    assert len(datos["items"]) == 1
    assert Decimal(datos["indicadores"]["capturado_kg"]) == 10
    assert cliente.get(ruta + "inventario", headers=ajeno).json()["total"] == 0
    assert (
        cliente.get(ruta + "capturas?hasta=1900-01-01", headers=admin).json()["total"]
        == 0
    )
    assert (
        cliente.get(ruta + "capturas?especie=" + str(uuid4()), headers=admin).json()[
            "total"
        ]
        == 0
    )
    origen = "/api/v1/trazabilidad/lotes/" + lotes[0]
    assert cliente.get(origen, headers=ajeno).status_code == 404
    assert cliente.get(origen, headers=comprador).status_code == 404
    propia = cliente.get(origen, headers=pescador).json()
    assert propia["movimientos"][0]["tipo"] == "INGRESO"
    assert "auditoria" not in propia
    auditable = cliente.get(origen, headers=admin).json()
    assert auditable["auditoria"] and auditable["origen"]["desembarque_id"]
