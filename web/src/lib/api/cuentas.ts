import { autenticar, protegido, registrarCuenta } from './cliente';
import type { Credenciales, RegistroCuenta, ResumenUsuarios, Usuario } from './tipos';

export const miCuenta = () => protegido<Usuario>('/usuarios/yo');
export const resumenUsuarios = () => protegido<ResumenUsuarios>('/administracion/resumen-usuarios');
export const registrar = (datos: RegistroCuenta) => registrarCuenta<Usuario>(datos);
export async function iniciarSesion(datos: Credenciales) {
  await autenticar(datos);
  return miCuenta();
}
