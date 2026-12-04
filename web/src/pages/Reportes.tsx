import { useCallback, useState } from 'react';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { EstadoVacio } from '../components/ui/EstadoVacio';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Skeleton } from '../components/ui/Skeleton';
import { Paginacion, Tabla } from '../components/ui/Tabla';
import type { Columna } from '../components/ui/Tabla';
import { etiquetaEstado, monedaReporte, ResumenActividad } from '../components/ui/ResumenActividad';
import { TrazabilidadComercial } from '../components/ui/TrazabilidadComercial';
import { useSesion } from '../features/auth/Sesion';
import { mensaje } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { consultarReporte, trazaLote, trazaPedido } from '../lib/api/reportes';
import type { FilaReporte, Reporte, SeccionReporte, TrazaLote, TrazaPedido } from '../lib/api/reportes';
import { fecha, numero } from '../lib/formato';

const titulos = { capturas: 'Capturas', inventario: 'Inventario', pedidos: 'Pedidos', ventas: 'Ventas entregadas' };
const estadosLote = ['REGISTRADO', 'PUBLICADO', 'AGOTADO', 'RETIRADO'];
const estadosPedido = ['PENDIENTE', 'CONFIRMADO', 'EN_PREPARACION', 'EN_TRANSITO', 'ENTREGADO', 'RECHAZADO', 'CANCELADO'];
const vacios = { desde: '', hasta: '', estado: '', busqueda: '' };

export function Reportes() {
  const { usuario } = useSesion();
  const comprador = usuario?.rol === 'RESTAURANTE';
  const [seccion, cambiarSeccion] = useState<SeccionReporte>(comprador ? 'pedidos' : 'capturas');
  const [filtros, cambiarFiltros] = useState(vacios);
  const [aplicados, aplicar] = useState(vacios);
  const [traza, cambiarTraza] = useState<TrazaLote | TrazaPedido | null>(null);
  const [error, cambiarError] = useState('');
  const [ocupado, cambiarOcupado] = useState(false);
  const porLote = seccion === 'capturas' || seccion === 'inventario';
  const titulo = comprador && seccion === 'ventas' ? 'Compras entregadas' : titulos[seccion];
  const cargar = useCallback((pagina: number) => consultarReporte(seccion, { ...aplicados, pagina: String(pagina) }), [seccion, aplicados]);
  const { resultado, recargar, cambiarPagina } = useListado<Reporte>(cargar);
  const { estado } = resultado;
  const datos = estado === 'listo' ? resultado.datos : null;

  async function abrir(id: string) {
    cambiarOcupado(true); cambiarError(''); cambiarTraza(null);
    try { cambiarTraza(await (porLote ? trazaLote(id) : trazaPedido(id))); }
    catch (fallo) { cambiarError(mensaje(fallo)); }
    finally { cambiarOcupado(false); }
  }

  const columnas: Columna<FilaReporte>[] = [
    { titulo: 'Fecha', contenido: f => fecha.format(new Date(f.fecha)) },
    { titulo: 'Estado', contenido: f => etiquetaEstado(f.estado) },
  ];
  if (porLote) {
    columnas.push({ titulo: 'Especie', contenido: f => f.grupo }, { titulo: 'Embarcación', contenido: f => f.embarcacion });
    if (seccion === 'capturas') columnas.push({ titulo: 'Peso (kg)', contenido: f => numero.format(Number(f.capturado_kg)) });
    else columnas.push(
      { titulo: 'Físico (kg)', contenido: f => numero.format(Number(f.fisico_kg)) },
      { titulo: 'Comprometido (kg)', contenido: f => numero.format(Number(f.comprometido_kg)) },
      { titulo: 'Disponible (kg)', contenido: f => numero.format(Number(f.disponible_kg)) },
    );
  } else columnas.push({ titulo: 'Pedido', contenido: f => f.id },
    { titulo: 'Importe acordado', contenido: f => f.importe == null ? '—' : monedaReporte.format(Number(f.importe)) });
  columnas.push({ titulo: 'Trazabilidad', contenido: f => <Button disabled={ocupado} className="boton-contorno"
    onClick={() => void abrir(f.id)}>Ver detalle</Button> });

  return <div className="panel">
    <CabeceraPagina seccion="Actividad comercial" titulo="Reportes y trazabilidad" />
    <Card><form className="filtros-gestion" onSubmit={e => { e.preventDefault(); aplicar(filtros); cambiarPagina(1); }}>
      <Campo id="tipo-reporte" etiqueta="Reporte"><Select id="tipo-reporte" value={seccion} disabled={ocupado} onChange={e => {
        cambiarSeccion(e.target.value as SeccionReporte); cambiarFiltros(vacios); aplicar(vacios);
        cambiarPagina(1); cambiarTraza(null); cambiarError('');
      }}>
        {Object.entries(titulos).filter(([k]) => !comprador || k === 'pedidos' || k === 'ventas')
          .map(([k, v]) => <option key={k} value={k}>{k === 'ventas' && comprador ? 'Compras entregadas' : v}</option>)}
      </Select></Campo>
      <Campo id="desde-reporte" etiqueta="Fecha inicial"><Input type="date" id="desde-reporte" value={filtros.desde}
        onChange={e => cambiarFiltros({ ...filtros, desde: e.target.value })} /></Campo>
      <Campo id="hasta-reporte" etiqueta="Fecha final"><Input type="date" min={filtros.desde || undefined} id="hasta-reporte" value={filtros.hasta}
        onChange={e => cambiarFiltros({ ...filtros, hasta: e.target.value })} /></Campo>
      {seccion !== 'ventas' && <Campo id="estado-reporte" etiqueta="Estado"><Select id="estado-reporte" value={filtros.estado}
        onChange={e => cambiarFiltros({ ...filtros, estado: e.target.value })}>
        <option value="">Todos los estados</option>
        {(porLote ? estadosLote : estadosPedido).map(v => <option value={v} key={v}>{etiquetaEstado(v)}</option>)}
      </Select></Campo>}
      <Campo id="buscar-reporte" etiqueta={porLote ? 'Especie, embarcación o matrícula' : 'Identificador de pedido'}>
        <Input id="buscar-reporte" maxLength={120} value={filtros.busqueda} onChange={e => cambiarFiltros({ ...filtros, busqueda: e.target.value })} />
      </Campo>
      <Button type="submit">Aplicar filtros</Button>
    </form>
    {seccion === 'inventario' && <p>Existencias actuales de los lotes registrados en el periodo.</p>}
    {seccion === 'ventas' && <p>Importes acordados de pedidos entregados en el periodo.</p>}
    </Card>
    {ocupado && <Skeleton mensaje="Consultando trazabilidad…" />}
    {error && <EstadoError mensaje={error} />}
    {traza && <TrazabilidadComercial datos={traza} cerrar={() => cambiarTraza(null)} />}
    {estado === 'cargando' && <Skeleton mensaje="Consultando reporte…" />}
    {estado === 'error' && <EstadoError mensaje="No se pudo obtener el reporte." reintentar={recargar} />}
    {estado === 'listo' && datos && <>
      <ResumenActividad datos={datos} titulo={porLote ? 'Lotes por especie' : 'Pedidos por estado'} />
      {datos.items.length ? <Tabla titulo={titulo} filas={datos.items} columnas={columnas} />
        : <EstadoVacio titulo="Sin registros en este periodo" mensaje="Cambia los filtros para ampliar la consulta." />}
      {datos.total > datos.tamano && <Paginacion pagina={datos.pagina} tamano={datos.tamano} total={datos.total} cambiar={cambiarPagina} />}
    </>}
  </div>;
}
