import { protegido } from './cliente';
import type { Pagina } from './gestion';

export type EstadoTurno = 'EN_ESPERA' | 'ATRACADA' | 'DESEMBARCANDO' | 'DESEMBARQUE_FINALIZADO' | 'DESPACHADA';
export type VistaTurnos = 'cola' | 'activos' | 'historial';
export interface Turno {
  id: string; embarcacion_id: string; embarcacion: string; matricula: string; orden: number;
  estado: EstadoTurno; posicion: number | null; fecha_solicitud: string;
  fecha_inicio: string | null; fecha_fin: string | null;
}
export interface Especie { id: string; nombre: string; categoria: string; activa: boolean }
export interface Restriccion {
  id: string; especie_id: string; fecha_inicio: string; fecha_fin: string; motivo: string; vigente: boolean;
}

function paginar(ruta: string, pagina: number, filtros: Record<string, string>) {
  return ruta + '?' + new URLSearchParams({ pagina: String(pagina), ...filtros });
}
function guardar<T>(ruta: string, datos: object, editar = false) {
  return protegido<T>(ruta, { method: editar ? 'PUT' : 'POST', body: JSON.stringify(datos) });
}

export const listarTurnos = (pagina: number, vista: VistaTurnos) =>
  protegido<Pagina<Turno>>(paginar('/turnos-desembarque', pagina, { vista }));
export const solicitarTurno = (embarcacion_id: string) => guardar<Turno>('/turnos-desembarque', { embarcacion_id });
export const avanzarTurno = (id: string, estado: EstadoTurno) =>
  guardar<Turno>('/turnos-desembarque/' + id + '/estado', { estado }, true);

export const listarEspecies = (pagina: number, busqueda: string, activa: string) =>
  protegido<Pagina<Especie>>(paginar('/especies', pagina, { busqueda, ...(activa ? { activa } : {}) }));
export const guardarEspecie = (datos: Omit<Especie, 'id'>, id?: string) =>
  guardar<Especie>('/especies' + (id ? '/' + id : ''), datos, Boolean(id));

export const listarRestricciones = (pagina: number, especie: string, vigente: string) =>
  protegido<Pagina<Restriccion>>(paginar('/especies/' + especie + '/restricciones', pagina, vigente ? { vigente } : {}));
export const guardarRestriccion = (especie: string, datos: Pick<Restriccion, 'fecha_inicio' | 'fecha_fin' | 'motivo'>, id?: string) =>
  guardar<Restriccion>('/especies/' + especie + '/restricciones' + (id ? '/' + id : ''), datos, Boolean(id));
