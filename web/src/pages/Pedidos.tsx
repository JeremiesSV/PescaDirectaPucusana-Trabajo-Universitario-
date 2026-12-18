import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useEffect, useState } from 'react';
import { useFieldArray, useForm } from 'react-hook-form';
import { Link, useLocation, useNavigate } from 'react-router-dom';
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
import { SeguimientoPedido } from '../components/ui/SeguimientoPedido';
import { Skeleton } from '../components/ui/Skeleton';
import { Tabla } from '../components/ui/Tabla';
import { useSesion } from '../features/auth/Sesion';
import { decimalPositivo, kg, soles } from '../features/gestion/decimales';
import { PagoPedido } from '../features/gestion/PagoPedido';
import { mensaje } from '../features/gestion/formularios';
import { Listado } from '../features/gestion/Listado';
import { useListado } from '../features/gestion/useListado';
import type { Oferta } from '../lib/api/lotes';
import {
  cambiarPedido, consultarPedido, deshacerPedido, eliminarPedido, guardarPedido, listarPedidos, opcionesPedido,
} from '../lib/api/pedidos';
import type { BorradorPedido, EstadoPedido, OpcionesPedido, VistaPedido } from '../lib/api/pedidos';

const estados: Record<EstadoPedido, string> = {
  BORRADOR: 'Borrador', PENDIENTE: 'Pendiente', CONFIRMADO: 'Confirmado', EN_PREPARACION: 'En preparación',
  EN_TRANSITO: 'En tránsito', ENTREGADO: 'Entregado', RECHAZADO: 'Rechazado', CANCELADO: 'Cancelado',
};
const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Lima' });
const importe = (valor: string | null) => valor === null ? 'Por calcular' : soles.format(Number(valor));
const catalogo = '/app/restaurante/catalogo';
const esquema = z.object({
  destino: z.string().trim().max(200, 'Usa hasta 200 caracteres.'),
  zona: z.string().max(100),
  detalles: z.array(z.object({
    lote_id: z.string(), cantidad_kg: decimalPositivo(9, 3),
    tipo_corte: z.string().min(1, 'Selecciona un corte.'),
    tipo_empaque: z.string().min(1, 'Selecciona un empaque.'),
    cantidad_hielo_kg: z.union([z.literal('0'), decimalPositivo(9, 3)]),
  })).max(100, 'Puedes guardar hasta 100 lotes.'),
});
const vacio: BorradorPedido = { destino: '', zona: '', detalles: [] };
type DesdeCatalogo = { lotes: Oferta[]; borradorId?: string };

function Resumen({ vista }: { vista: VistaPedido }) {
  const { resumen } = vista;
  return <Card className="cuenta-panel"><header><h2>Resumen comercial</h2>
    <Badge tono={vista.pedido.estado === 'BORRADOR' ? 'neutro' : 'activo'}>{estados[vista.pedido.estado]}</Badge></header>
    {resumen.detalles.length > 0 && <Tabla titulo="Detalle de importes"
      filas={resumen.detalles.map((d) => ({ ...d, id: d.seleccion.lote_id }))}
      columnas={[
        { titulo: 'Producto', contenido: (d) => d.especie },
        { titulo: 'Personalización', contenido: (d) => <>{d.seleccion.tipo_corte} · {d.seleccion.tipo_empaque}
          <br />{kg.format(Number(d.seleccion.cantidad_hielo_kg))} kg de hielo</> },
        { titulo: 'Cantidad', contenido: (d) => kg.format(Number(d.seleccion.cantidad_kg)) + ' kg' },
        { titulo: 'Precio por kg', contenido: (d) => importe(d.precio_unitario) },
        { titulo: 'Subtotal', contenido: (d) => importe(d.subtotal) },
        { titulo: 'Servicios', contenido: (d) => importe(d.costo_adicional) },
      ]} />}
    <dl className="form-gestion">
      <div><dt>Productos</dt><dd>{importe(resumen.subtotal)}</dd></div>
      <div><dt>Servicios adicionales</dt><dd>{importe(resumen.servicios)}</dd></div>
      <div><dt>Flete estimado de demostración</dt><dd>{importe(resumen.costo_flete)}</dd></div>
      <div><dt>Importe total</dt><dd>{importe(resumen.total)}</dd></div>
    </dl>
    {vista.borrador.destino && <p className="form-gestion">Destino {vista.borrador.destino} · {vista.borrador.zona || 'Zona pendiente'}</p>}
  </Card>;
}

function Editor({ vista, lotes, opciones, guardar, error, ocupado, ejecutar, borrar }: {
  vista: VistaPedido | null; lotes: Oferta[]; opciones: OpcionesPedido;
  guardar: (datos: BorradorPedido) => Promise<void>; error: string; ocupado: boolean;
  ejecutar: (accion: 'deshacer' | 'PENDIENTE') => void; borrar: () => void;
}) {
  const id = vista?.pedido.id;
  const actual = vista?.borrador ?? vacio;
  const agregados = lotes.filter((l) => !actual.detalles.some((d) => d.lote_id === l.id));
  const detalles = [...actual.detalles, ...agregados.map((lote) => ({
    lote_id: lote.id, cantidad_kg: Number(lote.cantidad_disponible) >= 1 ? '1' : lote.cantidad_disponible, tipo_corte: opciones.cortes[0] ?? '',
    tipo_empaque: opciones.empaques[0] ?? '', cantidad_hielo_kg: '0',
  }))];
  const [confirmarEliminar, cambiarConfirmar] = useState(false);
  const { register, control, handleSubmit, formState: { errors, isDirty } } = useForm<BorradorPedido>({
    resolver: zodResolver(esquema), defaultValues: { ...actual, detalles },
  });
  const campos = useFieldArray({ control, name: 'detalles' });
  const nombres = new Map([
    ...(vista?.resumen.detalles.map((d) => [d.seleccion.lote_id, d.especie] as const) ?? []),
    ...lotes.map((l) => [l.id, l.especie] as const),
  ]);
  return <div className="panel"><Card>
    <h2>{id ? 'Editar borrador' : 'Preparar pedido'}</h2>
    <p>Guarda los cambios para actualizar el resumen estimado antes de enviar.</p>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(guardar)}>
      <div className="columnas-gestion">
        <Campo id="destino-pedido" etiqueta="Dirección o punto de entrega" error={errors.destino?.message}>
          <Input {...register('destino')} {...atributosCampo('destino-pedido', errors.destino?.message)} />
        </Campo>
        <Campo id="zona-pedido" etiqueta="Zona de flete" error={errors.zona?.message}>
          <Select {...register('zona')} {...atributosCampo('zona-pedido', errors.zona?.message)}>
            <option value="">Elige una zona</option>
            {actual.zona && !opciones.zonas.includes(actual.zona) && <option value={actual.zona}>{actual.zona} · sin flete disponible</option>}
            {opciones.zonas.map((zona) => <option key={zona}>{zona}</option>)}
          </Select>
        </Campo>
      </div>
      {!opciones.zonas.length && <p role="status">Aún no hay zonas con flete configurado. Puedes guardar el borrador y enviarlo cuando haya una zona disponible.</p>}
      {!campos.fields.length && <p role="status">Agrega productos desde el catálogo para completar el pedido.</p>}
      {campos.fields.map((campo, i) => <fieldset key={campo.id} className="detalle-carrito">
        <legend>{nombres.get(campo.lote_id) ?? 'Lote ' + campo.lote_id}</legend>
        <div className="filtros-gestion">
          <Campo id={'peso-' + i} etiqueta="Cantidad (kg)" error={errors.detalles?.[i]?.cantidad_kg?.message}>
            <Input inputMode="decimal" {...register(`detalles.${i}.cantidad_kg`)}
              {...atributosCampo('peso-' + i, errors.detalles?.[i]?.cantidad_kg?.message)} />
          </Campo>
          <Campo id={'corte-' + i} etiqueta="Corte" error={errors.detalles?.[i]?.tipo_corte?.message}>
            <Select id={'corte-' + i} {...register(`detalles.${i}.tipo_corte`)}>
              {!opciones.cortes.includes(campo.tipo_corte) && <option>{campo.tipo_corte}</option>}
              {opciones.cortes.map((c) => <option key={c}>{c}</option>)}
            </Select>
          </Campo>
          <Campo id={'empaque-' + i} etiqueta="Empaque" error={errors.detalles?.[i]?.tipo_empaque?.message}>
            <Select id={'empaque-' + i} {...register(`detalles.${i}.tipo_empaque`)}>
              {!opciones.empaques.includes(campo.tipo_empaque) && <option>{campo.tipo_empaque}</option>}
              {opciones.empaques.map((c) => <option key={c}>{c}</option>)}
            </Select>
          </Campo>
          <Campo id={'hielo-' + i} etiqueta="Hielo (kg)" error={errors.detalles?.[i]?.cantidad_hielo_kg?.message}>
            <Input inputMode="decimal" readOnly={!opciones.hielo && campo.cantidad_hielo_kg === '0'} {...register(`detalles.${i}.cantidad_hielo_kg`)}
              {...atributosCampo('hielo-' + i, errors.detalles?.[i]?.cantidad_hielo_kg?.message)} />
          </Campo>
          <Button className="boton-contorno" onClick={() => campos.remove(i)}>Quitar</Button>
        </div>
      </fieldset>)}
      {errors.detalles?.root?.message && <EstadoError mensaje={errors.detalles.root.message} />}
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion">
        <Button type="submit" disabled={ocupado}>Guardar borrador</Button>
        <Link className="boton boton-contorno" to={catalogo} state={id ? { borradorId: id, pescadorId: vista?.pedido.pescador_id } : undefined}>Ir al catálogo</Link>
        {id && <Button className="boton-contorno" disabled={ocupado || !vista?.puede_deshacer || isDirty || !!agregados.length}
          onClick={() => ejecutar('deshacer')}>Deshacer último cambio</Button>}
        {id && <Button className="boton-contorno" disabled={ocupado} onClick={() => cambiarConfirmar(true)}>Eliminar borrador</Button>}
      </div>
    </form>
    {confirmarEliminar && <div className="acciones-gestion form-gestion">
      <span>¿Eliminar este borrador guardado?</span>
      <Button className="boton-peligro" disabled={ocupado} onClick={borrar}>Confirmar eliminación</Button>
      <Button className="boton-contorno" onClick={() => cambiarConfirmar(false)}>Conservar borrador</Button>
    </div>}
  </Card>
  {vista && <Resumen vista={vista} />}
  {vista && !isDirty && <Card><SeguimientoPedido id={vista.pedido.id} estado={vista.pedido.estado} visible={!!vista.borrador.zona} /></Card>}
  {id && <div className="acciones-gestion">
    <Button disabled={ocupado || isDirty || !!agregados.length || vista?.resumen.total == null || !vista.borrador.destino}
      onClick={() => ejecutar('PENDIENTE')}>Enviar pedido</Button>
  </div>}</div>;
}

export function Pedidos() {
  const { usuario } = useSesion();
  const restaurante = usuario?.rol === 'RESTAURANTE';
  const pescador = usuario?.rol === 'PESCADOR';
  const ubicacion = useLocation();
  const navegar = useNavigate();
  const filtroInicial = new URLSearchParams(ubicacion.search).get('estado') ?? '';
  const [filtro, cambiarFiltro] = useState(Object.hasOwn(estados, filtroInicial) ? filtroInicial : '');
  const [vista, cambiarVista] = useState<VistaPedido | null>(null);
  const [nuevo, cambiarNuevo] = useState(false);
  const [lotes, cambiarLotes] = useState<Oferta[]>([]);
  const [version, cambiarVersion] = useState(0);
  const [opciones, cambiarOpciones] = useState<OpcionesPedido | 'error' | null>(null);
  const [ocupado, cambiarOcupado] = useState(false);
  const [error, cambiarError] = useState('');
  const [confirmacion, cambiarConfirmacion] = useState<EstadoPedido | null>(null);
  const cargar = useCallback((p: number) => listarPedidos(p, filtro), [filtro]);
  const consulta = useListado(cargar);

  const cargarOpciones = useCallback(() => {
    cambiarOpciones(null);
    void opcionesPedido().then(cambiarOpciones, () => cambiarOpciones('error'));
  }, []);

  useEffect(() => { if (restaurante) cargarOpciones(); }, [restaurante, cargarOpciones]);

  useEffect(() => {
    const seleccionado = ubicacion.state as DesdeCatalogo | null;
    if (!restaurante || !seleccionado?.lotes?.length) return;
    const { lotes, borradorId } = seleccionado;
    navegar(ubicacion.pathname, { replace: true, state: null });
    cambiarLotes(lotes);
    if (borradorId) {
      cambiarOcupado(true);
      void consultarPedido(borradorId).then((pedido) => {
        cambiarVista(pedido);
        if (pedido.pedido.estado !== 'BORRADOR') cambiarError('Solo se pueden agregar lotes a un borrador.');
      }, (fallo: unknown) => cambiarError(mensaje(fallo))).finally(() => cambiarOcupado(false));
    } else cambiarNuevo(true);
  }, [restaurante, ubicacion.state, ubicacion.pathname, navegar]);

  async function operar(accion: () => Promise<VistaPedido | null>, exito?: string) {
    cambiarOcupado(true); cambiarError('');
    try {
      cambiarVista(await accion()); cambiarNuevo(false); cambiarLotes([]);
      cambiarVersion((v) => v + 1); cambiarConfirmacion(null); consulta.recargar();
      if (exito) toast.success(exito);
    } catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupado(false); }
  }

  const editar = restaurante && (nuevo || vista?.pedido.estado === 'BORRADOR');
  const estado = vista?.pedido.estado;
  const id = vista?.pedido.id;
  const acciones: [EstadoPedido, string][] = [];
  if (usuario?.rol === 'ADMINISTRADOR' && estado === 'EN_PREPARACION') acciones.push(['EN_TRANSITO', 'Registrar despacho']);
  if (usuario?.rol === 'ADMINISTRADOR' && estado === 'EN_TRANSITO') acciones.push(['ENTREGADO', 'Registrar entrega']);
  if (pescador && estado === 'PENDIENTE') acciones.push(['CONFIRMADO', 'Aceptar pedido'], ['RECHAZADO', 'Rechazar pedido']);
  if (pescador && estado === 'CONFIRMADO') acciones.push(['EN_PREPARACION', 'Iniciar preparación']);
  if (restaurante && estado && ['PENDIENTE', 'CONFIRMADO', 'EN_PREPARACION'].includes(estado)) acciones.push(['CANCELADO', 'Cancelar pedido']);

  return <div className="panel">
    <CabeceraPagina seccion={restaurante ? 'Compras' : 'Operación comercial'}
      titulo={restaurante ? 'Mis pedidos' : pescador ? 'Pedidos recibidos' : 'Supervisión de pedidos'} />
    <Card><div className="filtros-gestion">
      <Campo id="filtro-pedido" etiqueta="Filtrar por estado"><Select id="filtro-pedido" value={filtro} onChange={(e) => {
        cambiarFiltro(e.target.value); consulta.cambiarPagina(1);
      }}><option value="">Todos los estados</option>
        {Object.entries(estados).filter(([e]) => !pescador || e !== 'BORRADOR').map(([e, nombre]) =>
          <option key={e} value={e}>{nombre}</option>)}</Select></Campo>
      {restaurante && <Button disabled={ocupado} onClick={() => {
        cambiarVista(null); cambiarLotes([]); cambiarNuevo(true); cambiarError(''); cambiarVersion((v) => v + 1);
      }}>Nuevo borrador</Button>}
    </div></Card>
    {!editar && error && <EstadoError mensaje={error} />}
    {ocupado && <Skeleton mensaje="Procesando pedido…" />}
    {editar && (opciones === null ? <Skeleton /> : opciones === 'error'
      ? <EstadoError mensaje="No se pudieron cargar las opciones del pedido." reintentar={cargarOpciones} />
      : <Editor key={(id ?? 'nuevo') + '-' + version} vista={vista} lotes={lotes} opciones={opciones} error={error} ocupado={ocupado}
        guardar={(datos) => operar(() => guardarPedido(datos, id), 'Borrador guardado.')}
        ejecutar={(accion) => {
          if (!id) return;
          if (accion === 'deshacer') void operar(() => deshacerPedido(id), 'Último cambio deshecho.');
          else cambiarConfirmacion(accion);
        }}
        borrar={() => id && void operar(async () => { await eliminarPedido(id); return null; }, 'Borrador eliminado.')} />)}
    {vista && !editar && <>
      <Resumen vista={vista} />
      {estado === 'ENTREGADO' && usuario && <PagoPedido key={vista.pedido.id} id={vista.pedido.id} rol={usuario.rol} />}
      <Card><h2>Seguimiento</h2>
        {vista.historial.length ? <ol className="pasos-turno" aria-label="Historial de estados">
          {vista.historial.map((h) => <li key={h.id} aria-current={h.estado === estado ? 'step' : undefined}>
            {estados[h.estado]} · {fecha.format(new Date(h.fecha))}
          </li>)}</ol> : <p>El historial comenzará cuando se envíe el pedido.</p>}
        <SeguimientoPedido id={vista.pedido.id} estado={vista.pedido.estado} visible={!!vista.borrador.zona} />
        <div className="acciones-gestion form-gestion">
          {acciones.map(([e, titulo]) => <Button key={e} disabled={ocupado} onClick={() => cambiarConfirmacion(e)}>{titulo}</Button>)}
        </div>
      </Card>
    </>}
    {confirmacion && id && <Card>
      <h2>Confirmar cambio a {estados[confirmacion].toLowerCase()}</h2>
      {confirmacion === 'EN_TRANSITO' && <p>El despacho descuenta las existencias físicas y cierra el compromiso. El pedido deja de ser cancelable.</p>}
      <div className="acciones-gestion form-gestion">
        <Button disabled={ocupado} onClick={() => void operar(() => cambiarPedido(id, confirmacion), 'Estado del pedido actualizado.')}>Confirmar acción</Button>
        <Button className="boton-contorno" disabled={ocupado} onClick={() => cambiarConfirmacion(null)}>Volver</Button>
      </div>
    </Card>}
    <Listado consulta={consulta} vacio="No hay pedidos para este filtro.">
      {({ items }) => <Tabla titulo="Pedidos" filas={items} columnas={[
        { titulo: 'Pedido', contenido: (p) => p.id },
        { titulo: 'Fecha', contenido: (p) => fecha.format(new Date(p.fecha_creacion)) },
        { titulo: 'Estado', contenido: (p) => <Badge>{estados[p.estado]}</Badge> },
        { titulo: 'Flete estimado', contenido: (p) => importe(p.costo_flete) },
        { titulo: 'Acción', contenido: (p) => <Button className="boton-contorno" disabled={ocupado}
          onClick={() => void operar(() => consultarPedido(p.id))}>Ver pedido</Button> },
      ]} />}
    </Listado>
  </div>;
}
