import { protegido } from './cliente';
import type { Especie, Turno } from './desembarque';
import type { Pagina } from './gestion';

export type EstadoLote = 'REGISTRADO' | 'PUBLICADO' | 'AGOTADO' | 'RETIRADO';
export type Ajuste = 'AJUSTE_ENTRADA' | 'AJUSTE_SALIDA';
export interface RegistroLote {
  desembarque_id: string; especie_id: string; peso_inicial_kg: string; precio_kg: string;
}
export interface Captura {
  lote: RegistroLote & { id: string; pescador_id: string; estado: EstadoLote; fecha_registro: string };
  inventario: { cantidad_fisica: string; cantidad_comprometida: string; cantidad_disponible: string };
  especie: string; embarcacion_id: string; embarcacion: string; matricula: string; fecha_desembarque: string | null;
}
export interface Oferta {
  id: string; especie: string; embarcacion: string; precio_kg: string; cantidad_disponible: string;
  fecha_desembarque: string | null;
  pescador_id: string;
}
export interface Movimiento {
  id: string; tipo: 'INGRESO' | 'COMPROMISO' | 'LIBERACION' | 'DESPACHO' | Ajuste; cantidad: string; fecha: string; pedido_id: string | null;
}

function consultar<T>(ruta: string, pagina: number, filtros: Record<string, string> = {}) {
  const parametros = new URLSearchParams({ pagina: String(pagina) });
  Object.entries(filtros).forEach(([clave, valor]) => { if (valor) parametros.set(clave, valor); });
  return protegido<Pagina<T>>(ruta + '?' + parametros.toString());
}

const cuerpo = (method: 'POST' | 'PUT', datos: object) => ({ method, body: JSON.stringify(datos) });
export const catalogo = (p: number, filtros: Record<string, string>) => consultar<Oferta>('/catalogo', p, filtros);
export const capturas = (p: number, embarcacion_id = '') => consultar<Captura>('/lotes', p, { embarcacion_id });
export const especiesParaCaptura = (p: number) => consultar<Especie>('/lotes/especies', p);
export const ciclosCompletados = (p: number) => consultar<Turno>('/turnos-desembarque', p, { vista: 'completados' });
export const registrarLote = (datos: RegistroLote) => protegido<Captura>('/lotes', cuerpo('POST', datos));
export const cambiarEstadoLote = (id: string, estado: 'PUBLICADO' | 'RETIRADO') =>
  protegido<Captura>('/lotes/' + id + '/estado', cuerpo('PUT', { estado }));
export const ajustarLote = (id: string, tipo: Ajuste, cantidad: string) =>
  protegido<Captura>('/lotes/' + id + '/ajustes', cuerpo('POST', { tipo, cantidad }));
export const movimientosLote = (p: number, id: string) => consultar<Movimiento>('/lotes/' + id + '/movimientos', p);
