import argparse
import os
from getpass import getpass
from sys import stderr

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.composicion import preparar_servicios
from app.config import obtener_configuracion
from app.domain.errores import ClaveInvalida
from app.infrastructure.database.conexion import crear_motor
from app.presentation.schemas.auth import DatosCuenta


def crear_admin() -> int:
    try:
        datos = DatosCuenta(
            correo=os.getenv("ADMIN_INICIAL_CORREO", ""),
            nombre=os.getenv("ADMIN_INICIAL_NOMBRE", ""),
        )
        config = obtener_configuracion()
    except ValidationError:
        print(
            "Revisa el correo, nombre y configuración del administrador.", file=stderr
        )
        return 1

    motor = crear_motor(config.url_bd)
    try:
        servicio = preparar_servicios(config, motor).usuarios
        if servicio.correo_registrado(datos.correo):
            print("Ya existe una cuenta con ese correo.")
            return 0
        contrasena = os.getenv("ADMIN_INICIAL_CLAVE") or getpass("Contraseña inicial: ")
        creado = servicio.crear_admin(datos.nombre, datos.correo, contrasena)
        print(
            "Administrador creado."
            if creado
            else "Ya existe una cuenta con ese correo."
        )
    except ClaveInvalida:
        print(
            "La contraseña requiere de 12 a 128 caracteres, una letra y un dígito.",
            file=stderr,
        )
        return 1
    except (EOFError, KeyboardInterrupt):
        print("Se canceló la creación de la cuenta.", file=stderr)
        return 1
    except SQLAlchemyError:
        print("No se pudo acceder a la base de datos.", file=stderr)
        return 1
    finally:
        motor.dispose()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Administración de Pesca Directa Pucusana"
    )
    parser.add_argument("comando", choices=["crear-admin"])
    parser.parse_args()
    return crear_admin()


if __name__ == "__main__":
    raise SystemExit(main())
