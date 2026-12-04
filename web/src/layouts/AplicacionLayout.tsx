import { useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { modulos } from '../app/modulos';
import { roles } from '../app/roles';
import { Sidebar } from '../components/ui/Sidebar';
import { Topbar } from '../components/ui/Topbar';
import { useSesion } from '../features/auth/Sesion';

export function AplicacionLayout() {
  const [compacta, cambiarCompacta] = useState(false);
  const { usuario } = useSesion();
  const { pathname } = useLocation();
  if (!usuario) return null;
  const rol = roles[usuario.rol];
  const modulo = modulos[usuario.rol].find(({ id }) => pathname === rol.ruta + '/' + id);

  return <div className={'aplicacion ' + (compacta ? 'aplicacion-compacta' : '')}>
    <a className="saltar" href="#contenido">Saltar al contenido</a>
    <aside id="sidebar-escritorio" className="sidebar-escritorio"><Sidebar rol={usuario.rol} compacta={compacta} /></aside>
    <div className="aplicacion-cuerpo">
      <Topbar usuario={usuario} compacta={compacta} alternar={() => cambiarCompacta(!compacta)} />
      <main id="contenido" className="contenido-app" tabIndex={-1}>
        <nav className="migas" aria-label="Ruta de navegación">
          <Link to={rol.ruta}>Mi panel</Link><span aria-hidden>/</span>
          <span aria-current="page">{modulo?.nombre ?? 'Resumen'}</span>
        </nav>
        <Outlet />
      </main>
    </div>
  </div>;
}
