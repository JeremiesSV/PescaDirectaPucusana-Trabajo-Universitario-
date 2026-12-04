import { Compass, ShieldAlert } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useSesion } from '../features/auth/Sesion';

export function ErrorPagina({ codigo }: { codigo: 403 | 404 }) {
  const { usuario } = useSesion();
  const Icono = codigo === 403 ? ShieldAlert : Compass;
  return <section className="ancho error-pagina"><Icono size={42} aria-hidden />
    <h1>{codigo === 403 ? 'Acceso denegado' : 'Página no encontrada'}</h1>
    <p>{codigo === 403 ? 'Tu cuenta no tiene permisos para acceder a esta página.' : 'La dirección solicitada no existe.'}</p>
    <Link className="boton" to={usuario ? '/app' : '/'}>{usuario ? 'Volver a mi panel' : 'Volver al inicio'}</Link>
  </section>;
}
