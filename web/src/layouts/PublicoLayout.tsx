import { Link, NavLink, Outlet } from 'react-router-dom';
import { Marca } from '../components/Marca';
import { useSesion } from '../features/auth/Sesion';

export function PublicoLayout() {
  const { usuario } = useSesion();
  return <>
    <a className="saltar" href="#contenido">Saltar al contenido</a>
    <header className="cabecera-publica"><div className="ancho cabecera-interior">
      <Marca />
      <nav aria-label="Navegación principal">
        <NavLink className="enlace-inicio" to="/" end>Inicio</NavLink>
        {usuario ? <Link className="boton" to="/app">Mi panel</Link> : <>
          <NavLink to="/iniciar-sesion">Iniciar sesión</NavLink>
          <Link className="boton alta-cabecera" to="/registro">Crear cuenta</Link>
        </>}
      </nav>
    </div></header>
    <main id="contenido" tabIndex={-1}><Outlet /></main>
    <footer className="pie-publico"><div className="ancho">
      <Marca /><p>Comercio pesquero artesanal · Pucusana, Lima</p>
    </div></footer>
  </>;
}
