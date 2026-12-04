import { CircleAlert } from 'lucide-react';
import { Button } from './Button';

export function EstadoError({ mensaje, reintentar }: { mensaje: string; reintentar?: () => void }) {
  return <div className="estado-error" role="alert"><CircleAlert aria-hidden size={20} />
    <div><p>{mensaje}</p>{reintentar && <Button className="boton-contorno" onClick={reintentar}>Reintentar</Button>}</div>
  </div>;
}
