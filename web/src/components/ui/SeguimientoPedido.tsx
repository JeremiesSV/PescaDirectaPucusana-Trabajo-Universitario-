import { lazy, Suspense, useEffect, useState } from 'react';
import { consultarSeguimiento } from '../../lib/api/logistica';
import type { Seguimiento } from '../../lib/api/logistica';
import type { EstadoPedido } from '../../lib/api/pedidos';

const MapaRuta = lazy(() => import('./MapaRuta').then(modulo => ({ default: modulo.MapaRuta })));
const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Lima' });
const soles = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });

export function SeguimientoPedido({ id, estado, visible }: { id: string; estado: EstadoPedido; visible: boolean }) {
  const [datos, cargar] = useState<Seguimiento | null>(null);
  const [error, cambiarError] = useState(false);
  const [intento, reintentar] = useState(0);
  useEffect(() => {
    if (!visible) return;
    let activo = true;
    cargar(null);
    cambiarError(false);
    consultarSeguimiento(id).then(
      valor => { if (activo) cargar(valor); },
      () => { if (activo) cambiarError(true); },
    );
    return () => { activo = false; };
  }, [id, estado, visible, intento]);

  if (!visible) return null;
  return <section className="form-gestion seguimiento-logistico" aria-label="Seguimiento logístico">
    <h3>Seguimiento logístico</h3>
    {error ? <p role="alert">No se pudo consultar la ruta. <button type="button" onClick={() => reintentar(intento + 1)}>Reintentar</button></p> : !datos ?
      <p role="status">Consultando la ruta…</p> : <>
        <p>Recorrido referencial para la zona de entrega. Sin navegación GPS.</p>
        {datos.costo_flete != null && <p>Flete estimado de demostración <strong>{soles.format(Number(datos.costo_flete))}</strong></p>}
        {datos.despacho && <p>Salida {fecha.format(new Date(datos.despacho.fecha_salida))}
          {datos.despacho.fecha_entrega && <> · Entrega {fecha.format(new Date(datos.despacho.fecha_entrega))}</>}</p>}
        {datos.ruta ? <>
          <p>Distancia estimada <strong>{Number(datos.ruta.distancia_km).toLocaleString('es-PE')} km</strong></p>
          <ol className="pasos-turno" aria-label="Paradas de la ruta">
            {datos.ruta.nodos.map((nodo, i, nodos) => <li key={nodo.id}>
              {i === 0 ? 'Origen' : i === nodos.length - 1 ? 'Destino de zona' : 'Enlace'} · {nodo.nombre}
            </li>)}
          </ol>
          <Suspense fallback={<p role="status">Cargando mapa…</p>}><MapaRuta ruta={datos.ruta} /></Suspense>
        </> : <p>Esta zona aún no tiene un recorrido disponible.</p>}
      </>}
  </section>;
}
