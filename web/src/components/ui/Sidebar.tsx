import { LayoutDashboard } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { modulos } from '../../app/modulos';
import { roles } from '../../app/roles';
import type { Rol } from '../../lib/api/tipos';
import { Marca } from '../Marca';

export function Sidebar({ rol, compacta = false, cerrar }: { rol: Rol; compacta?: boolean; cerrar?: () => void }) {
  const base = roles[rol].ruta;
  return <div className={'sidebar ' + (compacta ? 'sidebar-compacta' : '')}>
    <Marca compacta={compacta} />
    <nav aria-label="Menú del panel">
      <NavLink to={base} end onClick={cerrar} aria-label="Resumen del panel" title="Resumen del panel">
        <LayoutDashboard size={20} aria-hidden /><span>Resumen</span>
      </NavLink>
      <p className="sidebar-label">Módulos</p>
      {modulos[rol].map(({ id, nombre, icono: Icono, etapa }) =>
        <NavLink key={id} to={base + '/' + id} onClick={cerrar} title={etapa ? nombre + ' · Pendiente' : nombre}
          aria-label={etapa ? nombre + ', pendiente, etapa ' + etapa : nombre}>
          <Icono size={20} aria-hidden /><span>{nombre}{etapa && <small>Pendiente</small>}</span>
        </NavLink>)}
    </nav>
  </div>;
}
