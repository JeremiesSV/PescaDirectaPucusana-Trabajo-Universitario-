import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Select } from '../components/ui/Select';
import { Tabla } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { mensaje } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { avanzarTurno, listarTurnos, solicitarTurno } from '../lib/api/desembarque';
import type { EstadoTurno, Turno, VistaTurnos } from '../lib/api/desembarque';
import { listarEmbarcaciones } from '../lib/api/gestion';
import { fecha } from '../lib/formato';

const secuencia: EstadoTurno[] = ['EN_ESPERA', 'ATRACADA', 'DESEMBARCANDO', 'DESEMBARQUE_FINALIZADO', 'DESPACHADA'];
const estado: Record<EstadoTurno, string> = {
  EN_ESPERA: 'En espera', ATRACADA: 'Atracada', DESEMBARCANDO: 'Desembarcando',
  DESEMBARQUE_FINALIZADO: 'Desembarque finalizado', DESPACHADA: 'Despachada',
};
const acciones: Partial<Record<EstadoTurno, string>> = {
  ATRACADA: 'Autorizar atraque', DESEMBARCANDO: 'Iniciar desembarque',
  DESEMBARQUE_FINALIZADO: 'Finalizar desembarque', DESPACHADA: 'Despachar',
};
const vistas: { id: VistaTurnos; nombre: string; vacio: string }[] = [
  { id: 'cola', nombre: 'Cola de atención', vacio: 'No hay turnos en espera.' },
  { id: 'activos', nombre: 'En atención', vacio: 'No hay ciclos en atención.' },
  { id: 'historial', nombre: 'Historial de ciclos', vacio: 'Aún no hay ciclos despachados.' },
];
const esquema = z.object({ embarcacion: z.string().min(1, 'Selecciona una embarcación.') });
const cargarBarcos = (p: number) => listarEmbarcaciones(p, '');
const fechaHora = new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Lima' });

function Solicitud({ actualizar }: { actualizar: () => void }) {
  const consulta = useListado(cargarBarcos);
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<z.infer<typeof esquema>>({
    resolver: zodResolver(esquema), defaultValues: { embarcacion: '' },
  });
  return <Card><h2>Solicitar turno</h2>
    <Listado consulta={consulta} vacio="Registra una embarcación propia antes de solicitar turno.">
      {({ items }) => <form className="form-gestion" onSubmit={handleSubmit(async ({ embarcacion }) => {
        cambiarError('');
        try {
          await solicitarTurno(embarcacion);
          reset(); consulta.recargar(); actualizar(); toast.success('Turno solicitado.');
        } catch (fallo) { cambiarError(mensaje(fallo)); }
      })}>
        <Campo id="turno-embarcacion" etiqueta="Embarcación" error={errors.embarcacion?.message}>
          <Select id="turno-embarcacion" {...register('embarcacion')}>
            <option value="">Selecciona una embarcación</option>
            {items.map((b) => <option key={b.id} value={b.id} disabled={!['Registrada', 'Despachada'].includes(b.estado_operativo)}>
              {b.nombre} · {b.matricula} · {b.estado_operativo}
            </option>)}
          </Select>
        </Campo>
        {error && <EstadoError mensaje={error} />}
        <Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Solicitando…' : 'Solicitar turno'}</Button>
      </form>}
    </Listado>
  </Card>;
}

export function Desembarque({ administrar }: { administrar: boolean }) {
  const [vista, cambiarVista] = useState<VistaTurnos>('cola');
  const [seguimiento, cambiarSeguimiento] = useState<Turno | null>(null);
  const [ocupado, cambiarOcupado] = useState(false);
  const [error, cambiarError] = useState('');
  const cargar = useCallback((p: number) => listarTurnos(p, vista), [vista]);
  const consulta = useListado(cargar);
  async function avanzar(turno: Turno, destino: EstadoTurno) {
    cambiarOcupado(true); cambiarError('');
    try {
      const nuevo = await avanzarTurno(turno.id, destino);
      cambiarSeguimiento(nuevo); toast.success('Estado actualizado.');
    } catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupado(false); consulta.recargar(); }
  }
  return <div className="panel">
    <CabeceraPagina seccion="Operación pesquera" titulo="Desembarque">
      {administrar ? 'La primera solicitud pendiente es la siguiente en recibir autorización de atraque.'
        : 'Solicita un turno y consulta el estado de tus embarcaciones.'}
    </CabeceraPagina>
    {!administrar && <Solicitud actualizar={consulta.recargar} />}
    <nav className="acciones-gestion" aria-label="Vistas de desembarque">
      {vistas.map((v) => <Button key={v.id} className={vista === v.id ? '' : 'boton-contorno'}
        aria-pressed={vista === v.id} onClick={() => { cambiarVista(v.id); consulta.cambiarPagina(1); }}>
        {v.nombre}
      </Button>)}
      <Button className="boton-contorno" onClick={consulta.recargar}>Actualizar listado</Button>
    </nav>
    {error && <EstadoError mensaje={error} />}
    {seguimiento && <Card><h2>Seguimiento de {seguimiento.embarcacion}</h2>
      <ol className="pasos-turno" aria-label="Progreso del ciclo">{secuencia.map((paso) =>
        <li key={paso} aria-current={paso === seguimiento.estado ? 'step' : undefined}>
          {estado[paso]}
        </li>)}</ol>
      <p>Inicio {seguimiento.fecha_inicio ? fechaHora.format(new Date(seguimiento.fecha_inicio)) : 'pendiente'}
        {' · '}Fin {seguimiento.fecha_fin ? fechaHora.format(new Date(seguimiento.fecha_fin)) : 'pendiente'}</p>
    </Card>}
    <Listado consulta={consulta} vacio={vistas.find((v) => v.id === vista)?.vacio ?? ''}>
      {({ items }) => <Tabla titulo="Turnos de desembarque" filas={items} columnas={[
        { titulo: vista === 'cola' ? 'Posición' : 'N.º de turno', contenido: (t) => vista === 'cola' ? t.posicion : t.orden },
        { titulo: 'Embarcación', contenido: (t) => <><strong>{t.embarcacion}</strong><br />{t.matricula}</> },
        { titulo: 'Estado', contenido: (t) => <Badge>{estado[t.estado]}</Badge> },
        { titulo: 'Solicitud', contenido: (t) => fecha.format(new Date(t.fecha_solicitud)) },
        { titulo: 'Acciones', contenido: (t) => {
          const siguiente = secuencia[secuencia.indexOf(t.estado) + 1];
          return <div className="acciones-gestion"><Button className="boton-contorno" onClick={() => cambiarSeguimiento(t)}>Ver ciclo</Button>
            {administrar && siguiente && (t.estado !== 'EN_ESPERA' || t.posicion === 1) &&
              <Button disabled={ocupado} onClick={() => void avanzar(t, siguiente)}>{acciones[siguiente]}</Button>}
          </div>;
        } },
      ]} />}
    </Listado>
  </div>;
}
