import { useState } from 'react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Tabla } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { mensaje } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { cambiarSuscripcion, especiesSuscripcion, suscripciones } from '../lib/api/notificaciones';

export function Suscripciones() {
  const [vista, cambiarVista] = useState<'especies' | 'activas'>('especies');
  const [error, cambiarError] = useState('');
  const [ocupada, cambiarOcupada] = useState<string | null>(null);
  const especies = useListado(especiesSuscripcion);
  const activas = useListado(suscripciones);
  async function guardar(id: string, activa: boolean) {
    cambiarOcupada(id); cambiarError('');
    try { await cambiarSuscripcion(id, activa); activas.recargar(); especies.recargar(); }
    catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupada(null); }
  }

  return <div className="panel">
    <CabeceraPagina seccion="Catálogo" titulo="Suscripciones por especie">
      Recibe avisos cuando se publiquen ofertas de las especies que sigues.
    </CabeceraPagina>
    <Card className="acciones-gestion">
      <Button className={vista === 'especies' ? '' : 'boton-contorno'} aria-pressed={vista === 'especies'}
        onClick={() => cambiarVista('especies')}>Especies disponibles</Button>
      <Button className={vista === 'activas' ? '' : 'boton-contorno'} aria-pressed={vista === 'activas'}
        onClick={() => cambiarVista('activas')}>Mis suscripciones</Button>
    </Card>
    {error && <EstadoError mensaje={error} />}
    {vista === 'especies' ? <Listado consulta={especies} vacio="Aún no hay especies activas.">
      {({ items }) => <Tabla titulo="Especies disponibles" filas={items} columnas={[
        { titulo: 'Especie', contenido: (e) => e.nombre },
        { titulo: 'Categoría', contenido: (e) => e.categoria },
        { titulo: 'Acciones', contenido: (e) => e.suscrita
          ? <Badge tono="activo">Suscrita</Badge>
          : <Button className="boton-contorno" disabled={ocupada !== null}
            onClick={() => void guardar(e.id, true)}>Suscribirme</Button> },
      ]} />}
    </Listado> : <Listado consulta={activas} vacio="Aún no tienes suscripciones activas.">
      {({ items }) => <Tabla titulo="Suscripciones activas" filas={items} columnas={[
        { titulo: 'Especie', contenido: (s) => s.especie_nombre ?? s.especie_id },
        { titulo: 'Acciones', contenido: (s) => <Button className="boton-contorno" disabled={ocupada !== null}
          onClick={() => void guardar(s.especie_id, false)}>Cancelar suscripción</Button> },
      ]} />}
    </Listado>}
  </div>;
}
