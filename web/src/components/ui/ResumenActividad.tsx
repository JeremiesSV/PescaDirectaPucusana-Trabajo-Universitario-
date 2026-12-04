import { Card } from './Card';
import { TarjetaIndicador } from './TarjetaIndicador';
import type { Reporte } from '../../lib/api/reportes';
import { numero } from '../../lib/formato';

export const etiquetasEstado: Readonly<Record<string, string>> = {
  REGISTRADO: 'Registrado', PUBLICADO: 'Publicado', AGOTADO: 'Agotado', RETIRADO: 'Retirado',
  PENDIENTE: 'Pendiente', CONFIRMADO: 'Confirmado', EN_PREPARACION: 'En preparación',
  EN_TRANSITO: 'En tránsito', ENTREGADO: 'Entregado', RECHAZADO: 'Rechazado', CANCELADO: 'Cancelado',
  EN_ESPERA: 'En espera', ATRACADA: 'Atracada', DESEMBARCANDO: 'Desembarcando',
  DESEMBARQUE_FINALIZADO: 'Desembarque finalizado', DESPACHADA: 'Despachada',
  INGRESO: 'Ingreso', COMPROMISO: 'Compromiso', LIBERACION: 'Liberación',
  DESPACHO: 'Despacho', AJUSTE_ENTRADA: 'Ajuste de entrada', AJUSTE_SALIDA: 'Ajuste de salida',
};
export const etiquetaEstado = (valor: string) => etiquetasEstado[valor] ?? valor;
export const monedaReporte = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });

const titulos: Record<string, string> = {
  registros: 'Registros', capturado_kg: 'Capturas (kg)', fisico_kg: 'Existencia física (kg)',
  comprometido_kg: 'Existencia comprometida (kg)', disponible_kg: 'Existencia disponible (kg)',
};

export function ResumenActividad({ datos, titulo }: { datos: Reporte; titulo: string }) {
  const maximo = Math.max(1, ...datos.grupos.map(g => g.cantidad));
  return <>
    <div className="indicadores">
      {Object.entries(datos.indicadores).map(([id, valor]) => id === 'importe'
        ? <Card key={id} className="indicador"><h3>Importe acordado</h3><strong>{monedaReporte.format(Number(valor))}</strong></Card>
        : <TarjetaIndicador key={id} titulo={titulos[id] ?? id} valor={Number(valor)} />)}
    </div>
    {!!datos.grupos.length && <Card className="grafico-reporte">
      <h2>{titulo}</h2>
      <ul>{datos.grupos.map(({ grupo, cantidad }) => {
        const etiqueta = etiquetaEstado(grupo);
        return <li key={grupo}>
          <span>{etiqueta}</span>
          <meter aria-label={etiqueta} min={0} max={maximo} value={cantidad} />
          <strong>{numero.format(cantidad)}</strong>
        </li>;
      })}</ul>
    </Card>}
  </>;
}
