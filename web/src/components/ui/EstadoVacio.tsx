import { Layers3 } from 'lucide-react';
import { Card } from './Card';

export function EstadoVacio({ titulo, mensaje }: { titulo: string; mensaje: string }) {
  return <Card className="estado-vacio"><Layers3 aria-hidden size={22} />
    <h2>{titulo}</h2><p>{mensaje}</p>
  </Card>;
}
