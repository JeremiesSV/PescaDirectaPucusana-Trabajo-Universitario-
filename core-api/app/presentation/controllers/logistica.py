from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints

from app.domain.entities.logistica import AristaLogistica, NodoLogistico
from app.domain.entities.usuario import RolUsuario, Usuario
from app.presentation.dependencias import ServiciosAPI, requiere_roles

router = APIRouter(prefix="/logistica", tags=["Logística"])
Admin = Annotated[Usuario, Depends(requiere_roles(RolUsuario.ADMINISTRADOR))]


class DatosNodo(BaseModel):
    nombre: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    zona: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    latitud: Annotated[Decimal, Field(ge=-90, le=90, decimal_places=6)]
    longitud: Annotated[Decimal, Field(ge=-180, le=180, decimal_places=6)]


class DatosArista(BaseModel):
    origen_id: UUID
    destino_id: UUID
    distancia_km: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]


class RedPublica(BaseModel):
    nodos: list[NodoLogistico]
    conexiones: list[AristaLogistica]


@router.get("/red")
def red(actor: Admin, servicios: ServiciosAPI) -> RedPublica:
    nodos, conexiones = servicios.rutas.red(actor)
    return RedPublica(nodos=nodos, conexiones=conexiones)


@router.post("/nodos", status_code=201)
def crear_nodo(
    datos: DatosNodo, actor: Admin, servicios: ServiciosAPI
) -> NodoLogistico:
    nodo = NodoLogistico(
        uuid4(), datos.nombre, datos.zona, datos.latitud, datos.longitud
    )
    servicios.rutas.guardar_nodo(actor, nodo, crear=True)
    return nodo


@router.put("/nodos/{id}")
def editar_nodo(
    id: UUID, datos: DatosNodo, actor: Admin, servicios: ServiciosAPI
) -> NodoLogistico:
    nodo = NodoLogistico(id, datos.nombre, datos.zona, datos.latitud, datos.longitud)
    servicios.rutas.guardar_nodo(actor, nodo, crear=False)
    return nodo


@router.put("/conexiones", status_code=204)
def conectar(datos: DatosArista, actor: Admin, servicios: ServiciosAPI) -> None:
    servicios.rutas.conectar(
        actor, datos.origen_id, datos.destino_id, datos.distancia_km
    )


@router.delete("/conexiones/{id}", status_code=204)
def quitar_conexion(id: UUID, actor: Admin, servicios: ServiciosAPI) -> None:
    servicios.rutas.quitar_conexion(actor, id)
