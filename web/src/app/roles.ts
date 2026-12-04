import type { Rol } from '../lib/api/tipos';

export const roles: Record<Rol, { nombre: string; ruta: string; titulo: string }> = {
  PESCADOR: { nombre: 'Pescador artesanal', ruta: '/app/pescador', titulo: 'Panel del pescador' },
  RESTAURANTE: { nombre: 'Restaurante o cevichería', ruta: '/app/restaurante', titulo: 'Panel del restaurante' },
  ADMINISTRADOR: { nombre: 'Administrador', ruta: '/app/administrador', titulo: 'Panel de administración' },
};
