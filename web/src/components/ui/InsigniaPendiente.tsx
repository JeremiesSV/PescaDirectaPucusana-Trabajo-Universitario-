import { Clock3 } from 'lucide-react';
import { Badge } from './Badge';

export function InsigniaPendiente({ etapa, publico = false }: { etapa: number; publico?: boolean }) {
  return <Badge tono="pendiente"><Clock3 size={14} aria-hidden />
    {publico ? 'Próximamente' : 'Pendiente'} · Etapa {etapa}
  </Badge>;
}
