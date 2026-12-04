import { useCallback, useState } from 'react';
import { Bell } from 'lucide-react';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Select } from '../components/ui/Select';
import { Listado } from '../features/gestion/Listado';
import { mensaje } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { listarNotificaciones, marcarLeida } from '../lib/api/notificaciones';

const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Lima' });

export function Notificaciones() {
  const [filtro, cambiarFiltro] = useState('');
  const [ocupada, cambiarOcupada] = useState<string | null>(null);
  const [error, cambiarError] = useState('');
  const cargar = useCallback((p: number) => listarNotificaciones(p, filtro), [filtro]);
  const consulta = useListado(cargar);

  async function leer(id: string) {
    cambiarOcupada(id); cambiarError('');
    try { await marcarLeida(id); consulta.recargar(); }
    catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupada(null); }
  }

  return <div className="panel">
    <div className="panel-banner"><Bell className="panel-emblema" aria-hidden />
      <CabeceraPagina seccion="Mi cuenta" titulo="Centro de notificaciones">
        Consulta las novedades de tus ofertas y pedidos.
      </CabeceraPagina>
    </div>
    <Card><div className="filtros-gestion">
      <Campo id="lectura-notificacion" etiqueta="Estado de lectura">
        <Select id="lectura-notificacion" value={filtro} onChange={(e) => {
          cambiarFiltro(e.target.value); consulta.cambiarPagina(1);
        }}>
          <option value="">Todas</option><option value="false">Sin leer</option><option value="true">Leídas</option>
        </Select>
      </Campo>
      <Button className="boton-contorno" onClick={consulta.recargar}>Actualizar</Button>
    </div></Card>
    {error && <EstadoError mensaje={error} />}
    <Listado consulta={consulta} vacio="No hay notificaciones para este filtro.">
      {({ items }) => <div className="panel">{items.map((n) => <Card key={n.id} className="fila-notificacion">
        <div><Badge tono={n.leida ? 'neutro' : 'activo'}>{n.leida ? 'Leída' : 'Sin leer'}</Badge>
          <h2>{n.titulo}</h2><p>{n.mensaje}</p><time dateTime={n.fecha}>{fecha.format(new Date(n.fecha))}</time></div>
        {!n.leida && <Button className="boton-contorno" disabled={ocupada !== null}
          onClick={() => void leer(n.id)}>{ocupada === n.id ? 'Guardando…' : 'Marcar como leída'}</Button>}
      </Card>)}</div>}
    </Listado>
  </div>;
}
