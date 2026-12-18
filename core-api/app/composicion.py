from datetime import timedelta
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app.application.services.autenticacion import ServicioAutenticacion
from app.application.services.desembarque import ServicioDesembarque, ServicioEspecies
from app.application.services.gestion import (
    ServicioAdministracion,
    ServicioEmbarcaciones,
    ServicioPerfiles,
)
from app.application.services.logistica import ServicioRutas
from app.application.services.lotes import ServicioLotes
from app.application.services.pagos import ServicioPagos
from app.application.services.pedidos import ServicioPedidos
from app.application.services.reportes import ServicioReportes
from app.application.services.usuarios import ServicioUsuarios
from app.config import Configuracion
from app.domain.patterns.estrategia_flete import (
    EstrategiaCalculoFlete,
    FleteFijo,
    FletePorDistanciaYPeso,
    ServicioFlete,
)
from app.domain.patterns.lote_pesca_factory import LotePescaFactory
from app.infrastructure.repositories.auth import preparar_transacciones
from app.infrastructure.security.gestores import GestorContrasenas, GestorJWT


class Servicios(NamedTuple):
    usuarios: ServicioUsuarios
    autenticacion: ServicioAutenticacion
    perfiles: ServicioPerfiles
    administracion: ServicioAdministracion
    embarcaciones: ServicioEmbarcaciones
    desembarque: ServicioDesembarque
    especies: ServicioEspecies
    lotes: ServicioLotes
    pedidos: ServicioPedidos
    pagos: ServicioPagos
    rutas: ServicioRutas
    reportes: ServicioReportes


def preparar_servicios(config: Configuracion, motor: Engine) -> Servicios:
    transaccion = preparar_transacciones(sessionmaker(motor))
    contrasenas = GestorContrasenas(
        config.argon2_time_cost, config.argon2_memory_cost, config.argon2_parallelism
    )
    jwt = GestorJWT(
        config.jwt_secret.get_secret_value(),
        config.jwt_issuer,
        config.jwt_audience,
        timedelta(minutes=config.access_token_minutes),
    )
    parametros = config.pedidos_parametros
    zonas: dict[str, tuple[Decimal, EstrategiaCalculoFlete]] = {
        nombre: (
            z.distancia_km,
            FleteFijo(z.base)
            if z.estrategia == "fijo"
            else FletePorDistanciaYPeso(z.base, z.por_km, z.por_kg),
        )
        for nombre, z in parametros.zonas.items()
    }
    return Servicios(
        ServicioUsuarios(transaccion, contrasenas),
        ServicioAutenticacion(
            transaccion, contrasenas, jwt, timedelta(days=config.refresh_token_days)
        ),
        ServicioPerfiles(transaccion, contrasenas),
        ServicioAdministracion(transaccion),
        ServicioEmbarcaciones(transaccion),
        ServicioDesembarque(transaccion),
        ServicioEspecies(transaccion),
        ServicioLotes(transaccion, LotePescaFactory()),
        ServicioPedidos(
            transaccion,
            ServicioFlete(zonas),
            parametros.corte,
            parametros.empaque,
            parametros.hielo,
        ),
        ServicioPagos(transaccion),
        ServicioRutas(transaccion),
        ServicioReportes(transaccion),
    )
