import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Skeleton } from '../components/ui/Skeleton';
import { Tabla } from '../components/ui/Tabla';
import { decimalPositivo, kg, soles } from '../features/gestion/decimales';
import { mensaje, mostrarCampos } from '../features/gestion/formularios';
import { Listado } from '../features/gestion/Listado';
import { useListado } from '../features/gestion/useListado';
import { listarEmbarcaciones } from '../lib/api/gestion';
import type { Pagina } from '../lib/api/gestion';
import {
  ajustarLote, cambiarEstadoLote, capturas, ciclosCompletados, especiesParaCaptura,
  movimientosLote, registrarLote,
} from '../lib/api/lotes';
import type { Captura, EstadoLote, RegistroLote } from '../lib/api/lotes';

const estados: Record<EstadoLote, string> = { REGISTRADO: 'Registrado', PUBLICADO: 'Publicado', AGOTADO: 'Agotado', RETIRADO: 'Retirado' };
const movimientos = { INGRESO: 'Ingreso inicial', AJUSTE_ENTRADA: 'Ajuste de entrada', AJUSTE_SALIDA: 'Ajuste de salida', COMPROMISO: 'Compromiso de pedido', LIBERACION: 'Liberación de pedido', DESPACHO: 'Despacho de pedido' };
const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Lima' });
const kilos = (valor: string) => kg.format(Number(valor)) + ' kg';
const esquemaLote = z.object({
  desembarque_id: z.string().min(1, 'Elige un desembarque completado.'),
  especie_id: z.string().min(1, 'Elige una especie.'),
  peso_inicial_kg: decimalPositivo(9, 3), precio_kg: decimalPositivo(10, 2),
});
const esquemaAjuste = z.object({ tipo: z.enum(['AJUSTE_ENTRADA', 'AJUSTE_SALIDA']), cantidad: decimalPositivo(9, 3) });
const cargarBarcos = (p: number) => listarEmbarcaciones(p, '');

function useOpciones<T>(cargar: (p: number) => Promise<Pagina<T>>) {
  const [datos, cambiarDatos] = useState<T[] | 'error' | null>(null);
  const [intento, cambiarIntento] = useState(0);
  useEffect(() => {
    let vigente = true;
    async function listar() {
      try {
        const elementos: T[] = [];
        let p = 1;
        let resultado: Pagina<T>;
        do {
          resultado = await cargar(p++);
          elementos.push(...resultado.items);
        } while (vigente && resultado.items.length && elementos.length < resultado.total);
        if (vigente) cambiarDatos(elementos);
      } catch { if (vigente) cambiarDatos('error'); }
    }
    void listar();
    return () => { vigente = false; };
  }, [cargar, intento]);
  return { datos, recargar: () => { cambiarDatos(null); cambiarIntento((n) => n + 1); } };
}

function Alta({ cerrar, guardado }: { cerrar: () => void; guardado: () => void }) {
  const turnos = useOpciones(ciclosCompletados);
  const especies = useOpciones(especiesParaCaptura);
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<RegistroLote>({
    resolver: zodResolver(esquemaLote),
    defaultValues: { desembarque_id: '', especie_id: '', peso_inicial_kg: '', precio_kg: '' },
  });
  return <Card><h2>Registrar captura</h2>
    <p>La procedencia se obtiene de la embarcación y el ciclo seleccionado.</p>
    {turnos.datos === 'error' || especies.datos === 'error'
      ? <EstadoError mensaje="No se pudieron cargar los desembarques o las especies."
        reintentar={() => { turnos.recargar(); especies.recargar(); }} />
      : turnos.datos === null || especies.datos === null ? <Skeleton />
      : !turnos.datos.length || !especies.datos.length
        ? <p role="status">{!turnos.datos.length ? 'Necesitas un ciclo de desembarque completado.' : 'No hay especies activas disponibles para registrar.'}</p>
        : <form className="form-gestion" noValidate onSubmit={handleSubmit(async (datos) => {
          cambiarError('');
          try { await registrarLote(datos); toast.success('Captura registrada.'); guardado(); }
          catch (fallo) {
            mostrarCampos(fallo, ['desembarque_id', 'especie_id', 'peso_inicial_kg', 'precio_kg'], setError);
            cambiarError(mensaje(fallo));
          }
        })}>
          <Campo id="desembarque_id" etiqueta="Desembarque completado" error={errors.desembarque_id?.message}>
            <Select {...register('desembarque_id')} {...atributosCampo('desembarque_id', errors.desembarque_id?.message)}>
              <option value="">Selecciona un ciclo</option>
              {turnos.datos.map((t) => <option key={t.id} value={t.id}>
                N.º {t.orden} · {t.embarcacion} · {t.matricula}{t.fecha_fin ? ' · ' + fecha.format(new Date(t.fecha_fin)) : ''}
              </option>)}
            </Select>
          </Campo>
          <Campo id="especie_id" etiqueta="Especie de la captura" error={errors.especie_id?.message}>
            <Select {...register('especie_id')} {...atributosCampo('especie_id', errors.especie_id?.message)}>
              <option value="">Selecciona una especie</option>{especies.datos.map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
            </Select>
          </Campo>
          {([['peso_inicial_kg', 'Peso inicial (kg)'], ['precio_kg', 'Precio por kg (S/)']] as const).map(([id, etiqueta]) =>
            <Campo key={id} id={id} etiqueta={etiqueta} error={errors[id]?.message}>
              <Input inputMode="decimal" {...register(id)} {...atributosCampo(id, errors[id]?.message)} />
            </Campo>,
          )}
          {error && <EstadoError mensaje={error} />}
          <Button type="submit" disabled={isSubmitting}>Guardar captura</Button>
        </form>}
    <div className="acciones-gestion form-gestion"><Button className="boton-contorno" onClick={cerrar} disabled={isSubmitting}>Cerrar registro</Button></div>
  </Card>;
}

function Detalle({ captura, administrar, actualizar, cerrar }: {
  captura: Captura; administrar: boolean; actualizar: (captura: Captura) => void; cerrar: () => void;
}) {
  const id = captura.lote.id;
  const cargar = useCallback((p: number) => movimientosLote(p, id), [id]);
  const consulta = useListado(cargar);
  const [error, cambiarError] = useState('');
  const [ocupado, cambiarOcupado] = useState(false);
  const [retiro, confirmarRetiro] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<z.infer<typeof esquemaAjuste>>({
    resolver: zodResolver(esquemaAjuste), defaultValues: { tipo: 'AJUSTE_ENTRADA', cantidad: '' },
  });

  async function operar(accion: () => Promise<Captura>, exito: string) {
    cambiarOcupado(true); cambiarError('');
    try {
      actualizar(await accion()); consulta.recargar(); confirmarRetiro(false); reset(); toast.success(exito);
    } catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupado(false); }
  }
  const { lote, inventario } = captura;
  return <section className="panel" aria-label="Detalle de captura">
    <Card className="cuenta-panel"><header><h2>{captura.especie} · {captura.embarcacion}</h2>
      <Badge tono={lote.estado === 'PUBLICADO' ? 'activo' : 'neutro'}>{estados[lote.estado]}</Badge></header>
      <dl>
        <div><dt>Matrícula</dt><dd>{captura.matricula}</dd></div>
        <div><dt>Ciclo de desembarque</dt><dd>{lote.desembarque_id}</dd></div>
        <div><dt>Desembarque completado</dt><dd>{captura.fecha_desembarque && fecha.format(new Date(captura.fecha_desembarque))}</dd></div>
        <div><dt>Registro de captura</dt><dd>{fecha.format(new Date(lote.fecha_registro))}</dd></div>
        <div><dt>Peso inicial</dt><dd>{kilos(lote.peso_inicial_kg)}</dd></div>
        <div><dt>Precio por kg</dt><dd>{soles.format(Number(lote.precio_kg))}</dd></div>
        <div><dt>Física / comprometida</dt><dd>{kilos(inventario.cantidad_fisica)} / {kilos(inventario.cantidad_comprometida)}</dd></div>
        <div><dt>Disponible</dt><dd>{kilos(inventario.cantidad_disponible)}</dd></div>
      </dl>
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion form-gestion">
        {!administrar && ['REGISTRADO', 'AGOTADO'].includes(lote.estado) && <Button disabled={ocupado || Number(inventario.cantidad_disponible) <= 0}
          onClick={() => void operar(() => cambiarEstadoLote(id, 'PUBLICADO'), 'Lote publicado.')}>Publicar lote</Button>}
        {!administrar && lote.estado !== 'RETIRADO' && !retiro &&
          <Button className="boton-contorno" disabled={ocupado} onClick={() => confirmarRetiro(true)}>Retirar lote</Button>}
        <Button className="boton-contorno" onClick={cerrar} disabled={ocupado}>Cerrar detalle</Button>
      </div>
      {retiro && <div className="form-gestion"><p>El retiro cierra la disponibilidad comercial de esta captura.</p>
        <div className="acciones-gestion"><Button className="boton-peligro" disabled={ocupado}
          onClick={() => void operar(() => cambiarEstadoLote(id, 'RETIRADO'), 'Lote retirado.')}>Confirmar retiro</Button>
          <Button className="boton-contorno" disabled={ocupado} onClick={() => confirmarRetiro(false)}>Cancelar</Button></div></div>}
      {!administrar && lote.estado !== 'RETIRADO' && <form className="filtros-gestion form-gestion" noValidate
        onSubmit={handleSubmit(({ tipo, cantidad }) => operar(() => ajustarLote(id, tipo, cantidad), 'Inventario actualizado.'))}>
        <Campo id="tipo-ajuste" etiqueta="Tipo de ajuste"><Select id="tipo-ajuste" {...register('tipo')}>
          <option value="AJUSTE_ENTRADA">Entrada</option><option value="AJUSTE_SALIDA">Salida</option>
        </Select></Campo>
        <Campo id="cantidad-ajuste" etiqueta="Cantidad del ajuste (kg)" error={errors.cantidad?.message}>
          <Input inputMode="decimal" {...register('cantidad')} {...atributosCampo('cantidad-ajuste', errors.cantidad?.message)} />
        </Campo>
        <Button type="submit" disabled={ocupado || isSubmitting}>Registrar ajuste</Button>
      </form>}
    </Card>
    <h2>Movimientos de inventario</h2>
    <Listado consulta={consulta} vacio="Aún no hay movimientos para esta captura.">
      {({ items }) => <Tabla titulo="Movimientos de inventario" filas={items} columnas={[
        { titulo: 'Fecha', contenido: (m) => fecha.format(new Date(m.fecha)) },
        { titulo: 'Operación', contenido: (m) => movimientos[m.tipo] },
        { titulo: 'Cantidad', contenido: (m) => kilos(m.cantidad) },
        { titulo: 'Pedido', contenido: (m) => m.pedido_id ?? '—' },
      ]} />}
    </Listado>
  </section>;
}

export function Lotes({ administrar }: { administrar: boolean }) {
  const [barco, cambiarBarco] = useState('');
  const [alta, cambiarAlta] = useState(false);
  const [seleccion, cambiarSeleccion] = useState<Captura | null>(null);
  const barcos = useOpciones(cargarBarcos);
  const cargar = useCallback((p: number) => capturas(p, barco), [barco]);
  const consulta = useListado(cargar);
  return <div className="panel">
    <CabeceraPagina seccion={administrar ? 'Administración' : 'Operación pesquera'} titulo={administrar ? 'Supervisión de inventario' : 'Lotes e inventario'}>
      {administrar ? 'Consulta existencias, procedencia y movimientos de las capturas registradas.'
        : 'Registra capturas, publica lotes y consulta tu historial de desembarque e inventario.'}
    </CabeceraPagina>
    <Card><div className="filtros-gestion">
      {barcos.datos === 'error' ? <EstadoError mensaje="No se pudo cargar el filtro de embarcaciones." reintentar={barcos.recargar} />
        : <Campo id="filtrar-captura" etiqueta="Filtrar por embarcación">
          <Select id="filtrar-captura" disabled={barcos.datos === null} value={barco} onChange={(evento) => {
            cambiarBarco(evento.target.value); cambiarSeleccion(null); consulta.cambiarPagina(1);
          }}>
            <option value="">{barcos.datos === null ? 'Cargando embarcaciones…' : 'Todas las embarcaciones'}</option>
            {barcos.datos?.map((b) => <option key={b.id} value={b.id}>{b.nombre} · {b.matricula}</option>)}
          </Select>
        </Campo>}
      {!administrar && <Button onClick={() => { cambiarAlta(true); cambiarSeleccion(null); }}>Registrar lote</Button>}
    </div></Card>
    {alta && <Alta cerrar={() => cambiarAlta(false)} guardado={() => { cambiarAlta(false); consulta.recargar(); }} />}
    {seleccion && <Detalle key={seleccion.lote.id} captura={seleccion} administrar={administrar}
      cerrar={() => cambiarSeleccion(null)} actualizar={(c) => { cambiarSeleccion(c); consulta.recargar(); }} />}
    <h2>Historial de capturas</h2>
    <Listado consulta={consulta} vacio="Aún no hay capturas para esta selección.">
      {({ items }) => <Tabla titulo="Historial de capturas" filas={items.map((c) => ({ ...c, id: c.lote.id }))} columnas={[
        { titulo: 'Especie', contenido: (c) => c.especie },
        { titulo: 'Embarcación', contenido: (c) => <>{c.embarcacion}<br />{c.matricula}</> },
        { titulo: 'Estado', contenido: (c) => <Badge>{estados[c.lote.estado]}</Badge> },
        { titulo: 'Disponible', contenido: (c) => kilos(c.inventario.cantidad_disponible) },
        { titulo: 'Acción', contenido: (c) => <Button className="boton-contorno"
          onClick={() => { cambiarAlta(false); cambiarSeleccion(c); }}>Ver captura</Button> },
      ]} />}
    </Listado>
  </div>;
}
