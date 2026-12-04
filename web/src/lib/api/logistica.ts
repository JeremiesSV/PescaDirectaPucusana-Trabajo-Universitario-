import { protegido } from './cliente';

export interface DatosNodo { nombre: string; zona: string; latitud: string; longitud: string }
export interface NodoLogistico extends DatosNodo { id: string }
export interface DatosConexion { origen_id: string; destino_id: string; distancia_km: string }
interface Conexion extends DatosConexion { id: string }
interface Red { nodos: NodoLogistico[]; conexiones: Conexion[] }
export interface RutaDistribucion { nodos: NodoLogistico[]; distancia_km: string }
interface Despacho { id: string; fecha_salida: string; fecha_entrega: string | null }
export interface Seguimiento { ruta: RutaDistribucion | null; despacho: Despacho | null; costo_flete: string | null }

export const consultarSeguimiento = (id: string) =>
  protegido<Seguimiento>('/pedidos/' + id + '/seguimiento');
export const consultarRed = () => protegido<Red>('/logistica/red');
export const guardarNodo = (datos: DatosNodo, id?: string) =>
  protegido<NodoLogistico>('/logistica/nodos' + (id ? '/' + id : ''),
    { method: id ? 'PUT' : 'POST', body: JSON.stringify(datos) });
export const guardarConexion = (datos: DatosConexion) =>
  protegido<void>('/logistica/conexiones', { method: 'PUT', body: JSON.stringify(datos) });
export const quitarConexion = (id: string) =>
  protegido<void>('/logistica/conexiones/' + id, { method: 'DELETE' });
