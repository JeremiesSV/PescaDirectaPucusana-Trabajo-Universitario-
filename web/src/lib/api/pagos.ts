import { protegido } from './cliente';

export type MetodoPago = 'YAPE' | 'PLIN' | 'TRANSFERENCIA_BANCARIA' | 'EFECTIVO_CONTRA_ENTREGA';
export type EstadoPago = 'PENDIENTE' | 'POR_CONFIRMAR' | 'CONFIRMADO';

export interface VistaPago {
  importe: string;
  metodo: MetodoPago | null;
  estado: EstadoPago;
  registrado_en: string | null;
  confirmado_en: string | null;
}

const ruta = (id: string) => '/pedidos/' + id + '/pago';
export const consultarPago = (id: string) => protegido<VistaPago>(ruta(id));
export const registrarPago = (id: string, metodo: MetodoPago) =>
  protegido<VistaPago>(ruta(id), { method: 'POST', body: JSON.stringify({ metodo }) });
export const confirmarPago = (id: string) =>
  protegido<VistaPago>(ruta(id) + '/confirmar', { method: 'POST' });
