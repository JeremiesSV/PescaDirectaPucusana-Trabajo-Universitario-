export type Rol = 'PESCADOR' | 'RESTAURANTE' | 'ADMINISTRADOR';
export type RolPublico = Exclude<Rol, 'ADMINISTRADOR'>;

export interface Usuario {
  id: string;
  nombre: string;
  correo: string;
  rol: Rol;
  activo: boolean;
  telefono: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface ResumenUsuarios {
  total: number;
  activos: number;
  inactivos: number;
  por_rol: Record<Rol, number>;
}

export interface Credenciales {
  correo: string;
  contrasena: string;
}

export interface RegistroCuenta extends Credenciales {
  nombre: string;
  rol: RolPublico;
  telefono?: string | null;
}
