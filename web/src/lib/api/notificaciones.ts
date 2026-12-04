import { protegido } from './cliente';
import type { Pagina } from './gestion';
import type { Especie } from './desembarque';

const base = '/api/notificaciones/v1';
export const actualizarCampana = 'pdp-notificaciones-actualizar';

export interface Notificacion {
  id: string; titulo: string; mensaje: string; leida: boolean; fecha: string;
}
export interface Suscripcion { id: string; especie_id: string; activa: boolean; especie_nombre: string | null }

export function contadorNotificaciones() {
  return protegido<{ pendientes: number }>(base + '/notificaciones/contador');
}

export function listarNotificaciones(pagina: number, leida: string) {
  return protegido<Pagina<Notificacion>>(base + '/notificaciones?' + new URLSearchParams({
    pagina: String(pagina), ...(leida ? { leida } : {}),
  }));
}

export async function marcarLeida(id: string) {
  await protegido<void>(base + '/notificaciones/' + id + '/lectura', { method: 'PUT' });
  window.dispatchEvent(new Event(actualizarCampana));
}

export const especiesSuscripcion = (pagina: number) => protegido<Pagina<Especie & { suscrita: boolean }>>(base + '/especies?pagina=' + pagina);
export const suscripciones = (pagina: number) => protegido<Pagina<Suscripcion>>(base + '/suscripciones?pagina=' + pagina);
export const cambiarSuscripcion = (id: string, activa: boolean) =>
  protegido<void>(base + '/suscripciones/' + id, { method: activa ? 'PUT' : 'DELETE' });
