import { Card } from './Card';
import { etiquetaEstado } from './ResumenActividad';
import { fecha, numero } from '../../lib/formato';
import type { TrazaLote, TrazaPedido, ValorReporte } from '../../lib/api/reportes';

const texto = (valor: ValorReporte | undefined) => String(valor ?? 'Sin registro');
const fechaEvento = (valor: ValorReporte | undefined) => valor ? fecha.format(new Date(String(valor))) : 'Sin registro';

function Origen({ lote }: { lote: TrazaLote }) {
  const o = lote.origen;
  return <section className="traza-origen">
    <h3>{texto(o.especie)} · {texto(o.embarcacion)}</h3>
    <dl className="traza-datos">
      <div><dt>Lote</dt><dd>{texto(o.id)}</dd></div>
      <div><dt>Matrícula</dt><dd>{texto(o.matricula)}</dd></div>
      <div><dt>Captura registrada</dt><dd>{fechaEvento(o.fecha_registro)} · {numero.format(Number(o.peso_inicial_kg))} kg</dd></div>
      <div><dt>Desembarque</dt><dd>{etiquetaEstado(texto(o.estado_desembarque))} · {fechaEvento(o.fecha_fin)}</dd></div>
      <div><dt>Ciclo de desembarque</dt><dd>{texto(o.desembarque_id)}</dd></div>
    </dl>
    <h4>Movimientos asociados</h4>
    {lote.movimientos.length ? <ol className="pasos-turno">{lote.movimientos.map(m =>
      <li key={texto(m.id)}>{fechaEvento(m.fecha)} · {etiquetaEstado(texto(m.tipo))} · {numero.format(Number(m.cantidad))} kg</li>)}</ol>
      : <p>Sin movimientos para esta consulta.</p>}
    {!!lote.operaciones.length && <><h4>Pedidos vinculados</h4><ul className="pasos-turno">{lote.operaciones.map(p =>
      <li key={texto(p.id)}>{texto(p.id)} · {etiquetaEstado(texto(p.estado))} · {numero.format(Number(p.cantidad_kg))} kg</li>)}</ul></>}
    {!!lote.auditoria?.length && <details><summary>Auditoría de las operaciones</summary>
      <ol className="pasos-turno">{lote.auditoria.map(a =>
        <li key={texto(a.id)}>{fechaEvento(a.fecha)} · {texto(a.descripcion)} · Responsable {texto(a.usuario_id)}</li>)}</ol>
    </details>}
  </section>;
}

export function TrazabilidadComercial({ datos, cerrar }: { datos: TrazaLote | TrazaPedido; cerrar: () => void }) {
  return <Card className="trazabilidad-comercial">
    <header><h2>Trazabilidad</h2><button type="button" className="boton boton-contorno" onClick={cerrar}>Cerrar detalle</button></header>
    {'pedido' in datos ? <>
      <h3>Historial del pedido</h3>
      <ol className="pasos-turno">{datos.historial.map((h, i) =>
        <li key={i}>{fechaEvento(h.fecha)} · {etiquetaEstado(texto(h.estado))}</li>)}</ol>
      {datos.despacho && <section><h3>Ruta de despacho · {datos.despacho.ruta.distancia_km} km</h3>
        <p>Salida {fechaEvento(datos.despacho.fecha_salida)} · Entrega {fechaEvento(datos.despacho.fecha_entrega)}</p>
        <ol className="pasos-turno">{datos.despacho.ruta.nodos.map(n => <li key={n.id}>{n.nombre}</li>)}</ol>
      </section>}
      {datos.lotes.length ? datos.lotes.map(l => <Origen key={texto(l.origen.id)} lote={l} />)
        : <p>La procedencia estará disponible cuando se confirme la compra.</p>}
    </> : <Origen lote={datos} />}
  </Card>;
}
