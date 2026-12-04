"""Flujo de demostración exclusivo del proyecto aislado pesca-etapa7-verificacion."""

import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import etapa6 as verificacion

verificacion.BASE = "http://localhost:18087"
verificacion.DC = [
    "docker", "compose", "--env-file", ".env.verificacion-etapa7",
    "-p", "pesca-etapa7-verificacion", "-f", "compose.yaml", "-f", "compose.test.yaml",
]
api = verificacion.api
CORE = verificacion.CORE


def principal() -> None:
    assert verificacion.compose("ps", "-q", "core-api").strip(), "Falta el proyecto aislado."
    admin = api("POST", CORE + "/auth/login", 200, datos={
        "correo": os.environ["ADMIN_INICIAL_CORREO"],
        "contrasena": os.environ["ADMIN_INICIAL_CLAVE"],
    })["access_token"]
    comprador, ajeno, vendedor = (
        verificacion.crear_usuario(rol) for rol in ("RESTAURANTE", "RESTAURANTE", "PESCADOR")
    )
    usa = uuid4().hex[:12]
    barco = api("POST", CORE + "/embarcaciones", 201, vendedor, {
        "nombre": "Embarcación de demostración " + usa, "matricula": usa.upper(),
    })["id"]
    turno = api("POST", CORE + "/turnos-desembarque", 201, vendedor, {"embarcacion_id": barco})["id"]
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO", "DESPACHADA"):
        api("PUT", CORE + f"/turnos-desembarque/{turno}/estado", 200, admin, {"estado": estado})
    especie = api("POST", CORE + "/especies", 201, admin, {
        "nombre": "Especie de demostración " + usa, "categoria": "Datos de demostración", "activa": True,
    })["id"]
    lote = verificacion.lote_publicado(vendedor, turno, especie)
    zonas = api("GET", CORE + "/pedidos/opciones", 200, comprador)["zonas"]
    assert {"Lima Sur", "Lima Centro"} <= set(zonas)
    pedido = api("POST", CORE + "/pedidos", 201, comprador, {
        "destino": "Dirección de demostración", "zona": "Lima Centro", "detalles": [
            {"lote_id": lote, "cantidad_kg": "3", "tipo_corte": "Entero", "tipo_empaque": "Caja"},
        ],
    })["pedido"]["id"]
    recurso = CORE + f"/pedidos/{pedido}"
    borrador = api("GET", recurso + "/seguimiento", 200, comprador)
    assert Decimal(borrador["ruta"]["distancia_km"]) == 62
    assert len(borrador["ruta"]["nodos"]) == 4
    assert Decimal(borrador["costo_flete"]) == Decimal("62.25")
    api("GET", recurso + "/seguimiento", 404, ajeno)
    api("GET", CORE + "/logistica/red", 403, comprador)

    def cambio(estado, actor, respuesta=200):
        return api("PUT", recurso + "/estado", respuesta, actor, {"estado": estado})

    assert cambio("PENDIENTE", comprador)["resumen"]["costo_flete"] == borrador["costo_flete"]
    cambio("EN_TRANSITO", admin, 409)
    cambio("CONFIRMADO", vendedor)
    cambio("EN_PREPARACION", vendedor)
    cambio("EN_TRANSITO", vendedor, 403)

    def inventario():
        datos = api("GET", CORE + "/lotes?tamano=100", 200, vendedor)
        inv = next(x["inventario"] for x in datos["items"] if x["lote"]["id"] == lote)
        return Decimal(inv["cantidad_fisica"]), Decimal(inv["cantidad_comprometida"])

    assert inventario() == (10, 3)
    red = api("GET", CORE + "/logistica/red", 200, admin)
    origen = borrador["ruta"]["nodos"][0]
    arista = next(a for a in red["conexiones"] if origen["id"] in (a["origen_id"], a["destino_id"]))
    api("DELETE", CORE + f"/logistica/conexiones/{arista['id']}", 204, admin)
    try:
        cambio("EN_TRANSITO", admin, 409)
        assert inventario() == (10, 3)
    finally:
        api("PUT", CORE + "/logistica/conexiones", 204, admin, {
            "origen_id": arista["origen_id"], "destino_id": arista["destino_id"], "distancia_km": "20",
        })

    with ThreadPoolExecutor(max_workers=2) as ejecutor:
        resultados = list(ejecutor.map(lambda _: cambio("EN_TRANSITO", admin), range(2)))
    assert all(x["resumen"]["costo_flete"] == borrador["costo_flete"] for x in resultados)
    assert inventario() == (7, 0)
    cambio("CANCELADO", comprador, 409)
    despacho = api("GET", recurso + "/seguimiento", 200, vendedor)
    assert Decimal(despacho["ruta"]["distancia_km"]) == 64
    assert despacho["despacho"]["fecha_entrega"] is None
    cambio("ENTREGADO", admin)
    cambio("ENTREGADO", admin)
    assert inventario() == (7, 0)
    entrega = api("GET", recurso + "/seguimiento", 200, comprador)
    assert entrega["despacho"]["fecha_entrega"] and entrega["ruta"] == despacho["ruta"]
    movimientos = api("GET", CORE + f"/lotes/{lote}/movimientos", 200, vendedor)["items"]
    assert [m["tipo"] for m in movimientos].count("DESPACHO") == 1

    def avisos_completos() -> bool:
        return all(
            len([n for n in verificacion.lista(actor) if pedido in n["mensaje"]
                 and n["mensaje"].endswith(sufijo)]) == 1
            for actor in (comprador, vendedor)
            for sufijo in ("en tránsito.", "entregado.")
        )

    verificacion.esperar(avisos_completos, "Faltan avisos únicos de despacho o entrega.")
    print("Demostración verificada: desembarque, lote, compra, ruta, despacho concurrente, entrega y avisos.")
    print("Inventario: 10 kg físicos / 3 kg comprometidos antes del despacho; 7 kg / 0 kg después y tras entregar.")


if __name__ == "__main__":
    principal()
