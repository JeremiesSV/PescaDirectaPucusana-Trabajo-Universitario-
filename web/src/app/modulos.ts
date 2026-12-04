import { Anchor, Bell, ChartNoAxesCombined, ClipboardList, Fish, Map, Package, ShipWheel, UserRound, Users, Warehouse } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { Rol } from '../lib/api/tipos';

type Modulo = { id: string; nombre: string; etapa?: number; icono: LucideIcon };
const perfil = { id: 'perfil', nombre: 'Mi perfil', icono: UserRound };
const embarcaciones = { id: 'embarcaciones', nombre: 'Embarcaciones', icono: ShipWheel };
const desembarque = { id: 'desembarque', nombre: 'Desembarque', icono: Anchor };
const catalogo = { id: 'catalogo', nombre: 'Catálogo', icono: Fish };
const notificaciones = { id: 'notificaciones', nombre: 'Centro de notificaciones', icono: Bell };
const pedidos = { id: 'pedidos', nombre: 'Pedidos', icono: Package };
const logistica = { id: 'logistica', nombre: 'Logística', icono: Map };
const reportes = { id: 'reportes', nombre: 'Reportes y trazabilidad', icono: ChartNoAxesCombined };
const inventario = { id: 'inventario', nombre: 'Lotes e inventario', icono: Warehouse };
export const modulos: Record<Rol, Modulo[]> = {
  PESCADOR: [perfil, embarcaciones, desembarque, inventario, catalogo, pedidos, notificaciones, logistica, reportes],
  RESTAURANTE: [perfil, catalogo, pedidos, { id: 'suscripciones', nombre: 'Suscripciones', icono: Bell }, notificaciones, logistica, reportes],
  ADMINISTRADOR: [perfil, { id: 'usuarios', nombre: 'Gestión de usuarios', icono: Users },
    { id: 'auditoria', nombre: 'Auditoría', icono: ClipboardList },
    embarcaciones, desembarque, { id: 'especies', nombre: 'Especies y restricciones', icono: Fish },
    catalogo, inventario, pedidos, notificaciones, logistica, reportes],
};
