import { Card } from './Card';
import { numero } from '../../lib/formato';

export function TarjetaIndicador({ titulo, valor }: { titulo: string; valor: number }) {
  return <Card className="indicador"><h3>{titulo}</h3><strong>{numero.format(valor)}</strong></Card>;
}
