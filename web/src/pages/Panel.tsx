import { Anchor, Fish, ShieldCheck, Utensils } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { modulos } from '../app/modulos';
import { roles } from '../app/roles';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Card } from '../components/ui/Card';
import { EstadoBadge } from '../components/ui/EstadoBadge';
import { EstadoError } from '../components/ui/EstadoError';
import { EstadoVacio } from '../components/ui/EstadoVacio';
import { InsigniaPendiente } from '../components/ui/InsigniaPendiente';
import { ResumenActividad } from '../components/ui/ResumenActividad';
import { Skeleton } from '../components/ui/Skeleton';
import { TarjetaIndicador } from '../components/ui/TarjetaIndicador';
import { useSesion } from '../features/auth/Sesion';
import { consultarReporte } from '../lib/api/reportes';
import { listarEmbarcaciones } from '../lib/api/gestion';
import type { Reporte } from '../lib/api/reportes';
import { resumenUsuarios } from '../lib/api/cuentas';
import type { ResumenUsuarios, Rol, Usuario } from '../lib/api/tipos';
import { fecha } from '../lib/formato';

const paneles = {
  PESCADOR: { Icono: Fish, texto: 'Supervisa tus capturas, existencias y pedidos recibidos.', accesos: ['desembarque', 'inventario', 'pedidos', 'reportes'] },
  RESTAURANTE: { Icono: Utensils, texto: 'Encuentra ofertas y sigue tus pedidos y compras entregadas.', accesos: ['catalogo', 'pedidos', 'suscripciones', 'reportes'] },
  ADMINISTRADOR: { Icono: ShieldCheck, texto: 'Supervisa la operación pesquera, los despachos y las cuentas de la plataforma.', accesos: ['usuarios', 'embarcaciones', 'logistica', 'reportes'] },
};

function DatosCuenta({ usuario }: { usuario: Usuario }) {
  return <Card className="cuenta-panel">
    <header><h2>Mi cuenta</h2><EstadoBadge activo={usuario.activo} /></header>
    <dl>
      <div><dt>Nombre</dt><dd>{usuario.nombre}</dd></div>
      <div><dt>Correo electrónico</dt><dd>{usuario.correo}</dd></div>
      <div><dt>Fecha de registro</dt><dd>{fecha.format(new Date(usuario.fecha_creacion))}</dd></div>
      {usuario.telefono && <div><dt>Teléfono</dt><dd>{usuario.telefono}</dd></div>}
    </dl>
  </Card>;
}

function IndicadoresAdmin() {
  const [intento, cambiarIntento] = useState(0);
  const [datos, cambiarDatos] = useState<ResumenUsuarios | 'error' | null>(null);
  useEffect(() => {
    let vigente = true;
    void resumenUsuarios().then(
      (respuesta) => { if (vigente) cambiarDatos(respuesta); },
      () => { if (vigente) cambiarDatos('error'); },
    );
    return () => { vigente = false; };
  }, [intento]);

  if (datos === null) return <Skeleton mensaje="Cargando resumen de usuarios…" />;
  if (datos === 'error') return <EstadoError mensaje="No se pudo cargar el resumen de usuarios."
    reintentar={() => { cambiarDatos(null); cambiarIntento((numero) => numero + 1); }} />;
  if (datos.total === 0) return <EstadoVacio titulo="Sin cuentas registradas" mensaje="Las cuentas registradas se mostrarán aquí." />;
  return <section aria-labelledby="resumen-cuentas">
    <h2 id="resumen-cuentas">Resumen de usuarios</h2>
    <div className="indicadores">
      <TarjetaIndicador titulo="Cuentas totales" valor={datos.total} />
      <TarjetaIndicador titulo="Activas" valor={datos.activos} />
      <TarjetaIndicador titulo="Inactivas" valor={datos.inactivos} />
      <TarjetaIndicador titulo="Pescadores" valor={datos.por_rol.PESCADOR} />
      <TarjetaIndicador titulo="Restaurantes" valor={datos.por_rol.RESTAURANTE} />
      <TarjetaIndicador titulo="Administradores" valor={datos.por_rol.ADMINISTRADOR} />
    </div>
  </section>;
}

function Operacion({ rol }: { rol: Rol }) {
  const [intento, reintentar] = useState(0);
  const [datos, cargar] = useState<{ pedidos: Reporte; ventas: Reporte; inventario: Reporte | null; barcos: number | null } | 'error' | null>(null);
  useEffect(() => {
    let vigente = true;
    cargar(null);
    void Promise.all([
      consultarReporte('pedidos', { tamano: '1' }),
      consultarReporte('ventas', { tamano: '1' }),
      rol === 'RESTAURANTE' ? Promise.resolve(null) : consultarReporte('inventario', { tamano: '1' }),
      rol === 'RESTAURANTE' ? Promise.resolve(null) : listarEmbarcaciones(1, '').then(d => d.total),
    ]).then(([pedidos, ventas, inventario, barcos]) => {
      if (vigente) cargar({ pedidos, ventas, inventario, barcos });
    }, () => { if (vigente) cargar('error'); });
    return () => { vigente = false; };
  }, [rol, intento]);

  if (datos === null) return <Skeleton mensaje="Consultando actividad comercial…" />;
  if (datos === 'error') return <EstadoError mensaje="No se pudo cargar la actividad comercial."
    reintentar={() => reintentar(v => v + 1)} />;
  return <section className="resumen-operacion" aria-label="Actividad comercial">
    <h2>Actividad comercial</h2>
    <div className="indicadores">
      {datos.barcos !== null && <TarjetaIndicador titulo="Embarcaciones" valor={datos.barcos} />}
      {datos.inventario && <TarjetaIndicador titulo="Existencias disponibles (kg)" valor={Number(datos.inventario.indicadores.disponible_kg)} />}
      <TarjetaIndicador titulo="Pedidos entregados" valor={datos.ventas.total} />
    </div>
    <ResumenActividad datos={{ ...datos.pedidos, indicadores: { registros: datos.pedidos.total, importe: datos.ventas.indicadores.importe } }}
      titulo="Pedidos por estado" />
    {!datos.pedidos.total && <EstadoVacio titulo="Sin pedidos registrados" mensaje="Los pedidos enviados aparecerán en este panel." />}
  </section>;
}

export function Panel() {
  const { usuario } = useSesion();
  if (!usuario) return null;
  const { Icono, texto, accesos } = paneles[usuario.rol];
  return <div className="panel">
    <div className="panel-banner"><Icono className="panel-emblema" aria-hidden />
      <CabeceraPagina seccion={roles[usuario.rol].nombre} titulo={roles[usuario.rol].titulo}>{texto}</CabeceraPagina>
    </div>
    <nav className="accesos-panel" aria-label="Accesos rápidos">{modulos[usuario.rol].filter(m => accesos.includes(m.id)).map(m =>
      <Link key={m.id} className="boton boton-contorno" to={m.id}><m.icono size={17} aria-hidden />{m.nombre}</Link>)}</nav>
    <Operacion rol={usuario.rol} />
    {usuario.rol === 'ADMINISTRADOR' && <IndicadoresAdmin />}
    <DatosCuenta usuario={usuario} />
  </div>;
}

export function ModuloPendiente({ rol }: { rol: Rol }) {
  const { modulo } = useParams();
  const configuracion = modulos[rol].find(({ id }) => id === modulo);
  if (!configuracion?.etapa) return <Navigate to="/404" replace />;
  return <div className="panel">
    <CabeceraPagina seccion={roles[rol].nombre} titulo={configuracion.nombre} />
    <Card className="modulo-pendiente">
      <Anchor size={28} aria-hidden />
      <h2>Módulo pendiente de implementación</h2>
      <InsigniaPendiente etapa={configuracion.etapa} />
      <Link className="boton boton-contorno" to={roles[rol].ruta}>Volver al resumen</Link>
    </Card>
  </div>;
}
