import { protegido } from './cliente';

export type SeccionReporte = 'capturas' | 'inventario' | 'pedidos' | 'ventas';
export type ValorReporte = string | number | null;
type Fila = Record<string, ValorReporte>;
export interface FilaReporte extends Fila { id: string; estado: string; fecha: string; grupo: string }
export interface Reporte {
  items: FilaReporte[];
  total: number;
  indicadores: Record<string, string | number>;
  grupos: { grupo: string; cantidad: number }[];
  pagina: number;
  tamano: number;
}
export interface TrazaLote { origen: Fila; movimientos: Fila[]; operaciones: Fila[]; auditoria?: Fila[] }
export interface TrazaPedido {
  pedido: Fila;
  historial: Fila[];
  lotes: TrazaLote[];
  despacho: { fecha_salida: string; fecha_entrega: string | null; ruta: {
    distancia_km: string | number; nodos: { id: string; nombre: string }[];
  } } | null;
}
export const consultarReporte = (seccion: SeccionReporte, filtros: Record<string, string> = {}) =>
  protegido<Reporte>('/reportes/' + seccion + '?' + new URLSearchParams(
    Object.entries(filtros).filter(([, valor]) => valor !== ''),
  ));
export const trazaLote = (id: string) => protegido<TrazaLote>('/trazabilidad/lotes/' + id);
export const trazaPedido = (id: string) => protegido<TrazaPedido>('/trazabilidad/pedidos/' + id);
