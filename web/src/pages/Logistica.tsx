import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Skeleton } from '../components/ui/Skeleton';
import { Tabla } from '../components/ui/Tabla';
import { FormularioNodo, FormularioConexion } from '../features/gestion/FormulariosLogistica';
import { mensaje } from '../features/gestion/formularios';
import { consultarRed, guardarConexion, guardarNodo, quitarConexion } from '../lib/api/logistica';
import type { DatosConexion, NodoLogistico } from '../lib/api/logistica';

function GestionRed() {
  const [red, cambiarRed] = useState<Awaited<ReturnType<typeof consultarRed>> | null>(null);
  const [error, cambiarError] = useState('');
  const [ocupado, cambiarOcupado] = useState(false);
  const [nodo, elegirNodo] = useState<NodoLogistico>();
  const [conexion, elegirConexion] = useState<DatosConexion>();
  const [versionNodo, cambiarVersionNodo] = useState(0);
  const [versionConexion, cambiarVersionConexion] = useState(0);
  const recargar = useCallback(() => {
    cambiarError('');
    void consultarRed().then(cambiarRed, (fallo: unknown) => cambiarError(mensaje(fallo)));
  }, []);
  useEffect(recargar, [recargar]);

  async function operar(accion: () => Promise<void>) {
    cambiarOcupado(true); cambiarError('');
    try { await accion(); cambiarRed(await consultarRed()); }
    catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupado(false); }
  }

  const nombre = (id: string) => red?.nodos.find(n => n.id === id)?.nombre ?? id;
  return <>
    {error && <EstadoError mensaje={error} reintentar={recargar} />}
    {!red ? !error && <Skeleton mensaje="Consultando la red logística…" /> : <>
      <div className="formularios-logistica">
        <FormularioNodo key={versionNodo} nodo={nodo} ocupado={ocupado} cancelar={() => elegirNodo(undefined)}
          guardar={datos => operar(async () => { await guardarNodo(datos, nodo?.id); elegirNodo(undefined); cambiarVersionNodo(v => v + 1); })} />
        <FormularioConexion key={versionConexion} conexion={conexion} nodos={red.nodos} ocupado={ocupado}
          guardar={datos => operar(async () => { await guardarConexion(datos); elegirConexion(undefined); cambiarVersionConexion(v => v + 1); })} />
      </div>
      {red.nodos.length ? <Tabla titulo="Nodos y destinos" filas={red.nodos} columnas={[
        { titulo: 'Nodo', contenido: n => n.nombre }, { titulo: 'Zona', contenido: n => n.zona },
        { titulo: 'Acción', contenido: n => <Button className="boton-contorno" onClick={() => elegirNodo(n)}>Editar nodo</Button> },
      ]} /> : <p>La red aún no tiene nodos.</p>}
      {red.conexiones.length ? <Tabla titulo="Conexiones bidireccionales" filas={red.conexiones} columnas={[
        { titulo: 'Primer nodo', contenido: c => nombre(c.origen_id) },
        { titulo: 'Segundo nodo', contenido: c => nombre(c.destino_id) },
        { titulo: 'Distancia', contenido: c => Number(c.distancia_km).toLocaleString('es-PE') + ' km' },
        { titulo: 'Acciones', contenido: c => <div className="acciones-gestion">
          <Button className="boton-contorno" onClick={() => elegirConexion(c)}>Editar distancia</Button>
          <Button className="boton-contorno" disabled={ocupado} onClick={() => {
            if (window.confirm('¿Retirar esta conexión de la red logística?')) void operar(() => quitarConexion(c.id));
          }}>Retirar</Button></div> },
      ]} /> : <p>La red aún no tiene conexiones.</p>}
    </>}
  </>;
}

export function Logistica({ administrar }: { administrar: boolean }) {
  return <div className="panel">
    <CabeceraPagina seccion="Distribución" titulo={administrar ? 'Operación logística' : 'Rutas y entregas'} />
    <Card>
      <h2>{administrar ? 'Despachos y entregas' : 'Seguimiento de pedidos'}</h2>
      <p>Consulta en cada pedido el recorrido referencial, la distancia y el flete estimado de demostración.</p>
      <div className="acciones-gestion form-gestion">
        {administrar ? <>
          <Link className="boton" to="../pedidos?estado=EN_PREPARACION">Pedidos en preparación</Link>
          <Link className="boton boton-contorno" to="../pedidos?estado=EN_TRANSITO">Pedidos en tránsito</Link>
        </> : <Link className="boton" to="../pedidos">Consultar pedidos</Link>}
      </div>
    </Card>
    {administrar && <GestionRed />}
  </div>;
}
