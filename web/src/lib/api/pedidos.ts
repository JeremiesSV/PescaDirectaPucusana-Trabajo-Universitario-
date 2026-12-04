import { protegido } from './cliente';
import type { Pagina } from './gestion';

export type EstadoPedido = 'BORRADOR' | 'PENDIENTE' | 'CONFIRMADO' | 'EN_PREPARACION' |
  'EN_TRANSITO' | 'ENTREGADO' | 'RECHAZADO' | 'CANCELADO';

export interface SeleccionPedido {
  lote_id: string; cantidad_kg: string; tipo_corte: string; tipo_empaque: string; cantidad_hielo_kg: string;
}
export interface BorradorPedido { destino: string; zona: string; detalles: SeleccionPedido[] }
export interface Pedido {
  id: string; comprador_id: string; pescador_id: string | null; destino_id: string | null;
  estado: EstadoPedido; fecha_creacion: string; costo_flete: string | null;
}
export interface VistaPedido {
  pedido: Pedido; borrador: BorradorPedido; puede_deshacer: boolean;
  resumen: {
    detalles: { seleccion: SeleccionPedido; especie: string; precio_unitario: string; costo_adicional: string; subtotal: string }[];
    subtotal: string; servicios: string; costo_flete: string | null; total: string | null;
  };
  historial: { id: string; usuario_id: string; estado: EstadoPedido; fecha: string }[];
}
export interface OpcionesPedido { zonas: string[]; cortes: string[]; empaques: string[]; hielo: boolean }

const raiz = '/pedidos';
const cuerpo = (method: string, datos?: object) => ({ method, body: datos && JSON.stringify(datos) });
export const opcionesPedido = () => protegido<OpcionesPedido>(raiz + '/opciones');
export const listarPedidos = (pagina: number, estado: string) => protegido<Pagina<Pedido>>(
  raiz + '?' + new URLSearchParams({ pagina: String(pagina), ...(estado ? { estado } : {}) }),
);
export const consultarPedido = (id: string) => protegido<VistaPedido>(raiz + '/' + id);
export const guardarPedido = (datos: BorradorPedido, id?: string) => protegido<VistaPedido>(
  id ? raiz + '/' + id + '/borrador' : raiz, cuerpo(id ? 'PUT' : 'POST', datos),
);
export const deshacerPedido = (id: string) => protegido<VistaPedido>(raiz + '/' + id + '/deshacer', cuerpo('POST'));
export const eliminarPedido = (id: string) => protegido<void>(raiz + '/' + id, cuerpo('DELETE'));
export const cambiarPedido = (id: string, estado: EstadoPedido) =>
  protegido<VistaPedido>(raiz + '/' + id + '/estado', cuerpo('PUT', { estado }));
