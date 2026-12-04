import { Route, Routes } from 'react-router-dom';
import { RedirigirPanel, RutaProtegida } from './app/RutaProtegida';
import { roles } from './app/roles';
import { Toast } from './components/ui/Toast';
import { ProveedorSesion } from './features/auth/Sesion';
import { AplicacionLayout } from './layouts/AplicacionLayout';
import { PublicoLayout } from './layouts/PublicoLayout';
import type { Rol } from './lib/api/tipos';
import { Desembarque } from './pages/Desembarque';
import { Especies } from './pages/Especies';
import { Catalogo } from './pages/Catalogo';
import { Logistica } from './pages/Logistica';
import { Lotes } from './pages/Lotes';
import { Notificaciones } from './pages/Notificaciones';
import { Suscripciones } from './pages/Suscripciones';
import { Reportes } from './pages/Reportes';
import { Pedidos } from './pages/Pedidos';
import { Auditoria } from './pages/Auditoria';
import { Embarcaciones } from './pages/Embarcaciones';
import { Perfil } from './pages/Perfil';
import { Usuarios } from './pages/Usuarios';
import { Acceso } from './pages/Acceso';
import { ErrorPagina } from './pages/ErrorPagina';
import { Inicio } from './pages/Inicio';
import { ModuloPendiente, Panel } from './pages/Panel';

export default function App() {
  return <ProveedorSesion>
    {import.meta.env.VITE_DATOS_DEMO === 'true' && <div className="aviso-demostracion" role="note">Datos de demostración</div>}
    <Routes>
      <Route element={<PublicoLayout />}>
        <Route index element={<Inicio />} />
        <Route path="iniciar-sesion" element={<Acceso registro={false} />} />
        <Route path="registro" element={<Acceso registro />} />
        <Route path="403" element={<ErrorPagina codigo={403} />} />
        <Route path="404" element={<ErrorPagina codigo={404} />} />
        <Route path="*" element={<ErrorPagina codigo={404} />} />
      </Route>
      <Route element={<RutaProtegida />}>
        <Route path="/app" element={<RedirigirPanel />} />
      </Route>
      {(Object.keys(roles) as Rol[]).map((rol) =>
        <Route key={rol} element={<RutaProtegida rol={rol} />}>
          <Route path={roles[rol].ruta} element={<AplicacionLayout />}>
            <Route index element={<Panel />} />
            <Route path="catalogo" element={<Catalogo />} />
            <Route path="logistica" element={<Logistica administrar={rol === 'ADMINISTRADOR'} />} />
            <Route path="reportes" element={<Reportes />} />
            <Route path="pedidos" element={<Pedidos />} />
            <Route path="notificaciones" element={<Notificaciones />} />
            {rol === 'RESTAURANTE' && <Route path="suscripciones" element={<Suscripciones />} />}
            {rol !== 'RESTAURANTE' && <Route path="inventario" element={<Lotes administrar={rol === 'ADMINISTRADOR'} />} />}
            <Route path="perfil" element={<Perfil />} />
            {rol !== 'RESTAURANTE' && <Route path="embarcaciones" element={<Embarcaciones administrar={rol === 'ADMINISTRADOR'} />} />}
            {rol !== 'RESTAURANTE' && <Route path="desembarque" element={<Desembarque administrar={rol === 'ADMINISTRADOR'} />} />}
            {rol === 'ADMINISTRADOR' && <>
              <Route path="especies" element={<Especies />} />
              <Route path="usuarios" element={<Usuarios />} />
              <Route path="auditoria" element={<Auditoria />} />
            </>}
            <Route path=":modulo" element={<ModuloPendiente rol={rol} />} />
            <Route path="*" element={<ErrorPagina codigo={404} />} />
          </Route>
        </Route>)}
    </Routes>
    <Toast />
  </ProveedorSesion>;
}
