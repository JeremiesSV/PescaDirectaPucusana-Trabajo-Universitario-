import { protegido } from './cliente';
import type { Rol, Usuario } from './tipos';

export interface Pagina<T> { items: T[]; total: number; pagina: number; tamano: number }
export interface Embarcacion {
  id: string; pescador_id: string; nombre: string; matricula: string; estado_operativo: string;
}
export interface Auditoria {
  id: string; usuario_id: string; accion: string; tipo_entidad: string;
  entidad_id: string; descripcion: string; fecha: string;
}
export type Perfil = Pick<Usuario, 'nombre' | 'correo' | 'telefono'>;
export type DatosEmbarcacion = Pick<Embarcacion, 'nombre' | 'matricula'>;
export type GestionUsuario = Pick<Usuario, 'rol' | 'activo'>;

const enviar = (method: 'POST' | 'PUT', datos: object) => ({ method, body: JSON.stringify(datos) });
function consulta(ruta: string, pagina: number, filtros: Record<string, string> = {}) {
  return ruta + '?' + new URLSearchParams({ pagina: String(pagina), tamano: '20', ...filtros });
}

export const guardarPerfil = (datos: Perfil) => protegido<Usuario>('/usuarios/yo', enviar('PUT', datos));
export const cambiarContrasena = (datos: { contrasena_actual: string; contrasena_nueva: string }) =>
  protegido<void>('/usuarios/yo/contrasena', enviar('PUT', datos));
export const listarUsuarios = (pagina: number, filtros: { busqueda: string; rol?: Rol; activo?: string }) =>
  protegido<Pagina<Usuario>>(consulta('/administracion/usuarios', pagina, Object.fromEntries(
    Object.entries(filtros).filter((entry): entry is [string, string] => Boolean(entry[1])),
  )));
export const guardarUsuario = (id: string, datos: GestionUsuario) =>
  protegido<Usuario>('/administracion/usuarios/' + id, enviar('PUT', datos));
export const listarEmbarcaciones = (pagina: number, busqueda: string) =>
  protegido<Pagina<Embarcacion>>(consulta('/embarcaciones', pagina, { busqueda }));
export const guardarEmbarcacion = (datos: DatosEmbarcacion, id?: string) => protegido<Embarcacion>(
  id ? '/embarcaciones/' + id : '/embarcaciones', enviar(id ? 'PUT' : 'POST', datos),
);
export const listarAuditoria = (pagina: number) =>
  protegido<Pagina<Auditoria>>(consulta('/administracion/auditoria', pagina));
