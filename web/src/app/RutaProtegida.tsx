import { Navigate, Outlet } from 'react-router-dom';
import { EstadoError } from '../components/ui/EstadoError';
import { Skeleton } from '../components/ui/Skeleton';
import { useSesion } from '../features/auth/Sesion';
import type { Rol } from '../lib/api/tipos';
import { roles } from './roles';

export function RutaProtegida({ rol }: { rol?: Rol }) {
  const sesion = useSesion();
  if (sesion.estado === 'cargando') return <main className="ancho seccion-publica"><Skeleton mensaje="Comprobando sesión…" /></main>;
  if (sesion.estado === 'error') return <main className="ancho seccion-publica">
    <EstadoError mensaje="No se pudo comprobar tu sesión." reintentar={() => void sesion.restaurar()} />
  </main>;
  if (!sesion.usuario) return <Navigate to="/iniciar-sesion" replace />;
  if (rol && sesion.usuario.rol !== rol) return <Navigate to="/403" replace />;
  return <Outlet />;
}

export function RedirigirPanel() {
  const { usuario } = useSesion();
  return usuario ? <Navigate to={roles[usuario.rol].ruta} replace /> : null;
}
