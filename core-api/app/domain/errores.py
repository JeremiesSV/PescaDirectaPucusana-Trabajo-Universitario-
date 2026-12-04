class ErrorDominio(Exception):
    codigo: str
    mensaje: str
    campo: str | None = None


class CorreoDuplicado(ErrorDominio):
    codigo = "CORREO_DUPLICADO"
    mensaje = "Ya existe una cuenta con ese correo."
    campo = "correo"


class CredencialesInvalidas(ErrorDominio):
    codigo = "CREDENCIALES_INVALIDAS"
    mensaje = "Credenciales inválidas"


class CuentaDeshabilitada(ErrorDominio):
    codigo = "CUENTA_DESHABILITADA"
    mensaje = "La cuenta está deshabilitada."


class SinPermiso(ErrorDominio):
    codigo = "SIN_PERMISO"
    mensaje = "No tienes permiso para realizar esta operación."


class RecursoInexistente(ErrorDominio):
    codigo = "NO_ENCONTRADO"
    mensaje = "No se encontró el recurso."


class MatriculaDuplicada(ErrorDominio):
    codigo = "MATRICULA_DUPLICADA"
    mensaje = "Ya existe una embarcación con esa matrícula."
    campo = "matricula"


class ClaveActualInvalida(ErrorDominio):
    codigo = "CLAVE_ACTUAL_INVALIDA"
    mensaje = "La contraseña actual es incorrecta."
    campo = "contrasena_actual"


class ClaveInvalida(ErrorDominio):
    codigo = "CLAVE_INVALIDA"
    mensaje = "La contraseña debe cumplir la longitud requerida e incluir una letra y un dígito."
    campo = "contrasena"


class TurnoActivo(ErrorDominio):
    codigo = "TURNO_ACTIVO"
    mensaje = "La embarcación ya tiene un turno activo."


class TurnoFueraDeOrden(ErrorDominio):
    codigo = "TURNO_FUERA_DE_ORDEN"
    mensaje = "Primero debe atenderse el turno que está al frente de la cola."


class TransicionInvalida(ErrorDominio):
    codigo = "TRANSICION_INVALIDA"
    mensaje = "El turno no admite ese cambio de estado."


class EspecieDuplicada(ErrorDominio):
    codigo = "ESPECIE_DUPLICADA"
    mensaje = "Ya existe una especie con ese nombre."
    campo = "nombre"


class EspecieNoPublicable(ErrorDominio):
    codigo = "ESPECIE_NO_PUBLICABLE"
    mensaje = "La especie está inactiva o tiene una restricción vigente."


class DesembarqueIncompleto(ErrorDominio):
    codigo = "DESEMBARQUE_INCOMPLETO"
    mensaje = "La captura debe corresponder a un desembarque completado."


class CantidadInvalida(ErrorDominio):
    codigo = "CANTIDAD_INVALIDA"
    mensaje = "El peso y el precio deben ser mayores que cero."


class InventarioInvalido(ErrorDominio):
    codigo = "INVENTARIO_INVALIDO"
    mensaje = "Las existencias disponibles o comprometidas impiden la operación."


class RangoPrecioInvalido(ErrorDominio):
    codigo = "RANGO_PRECIO_INVALIDO"
    mensaje = "El precio máximo debe ser igual o superior al mínimo."
    campo = "precio_maximo"


class PedidoInvalido(ErrorDominio):
    codigo = "PEDIDO_INVALIDO"
    mensaje = "El pedido no cumple los requisitos."

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
