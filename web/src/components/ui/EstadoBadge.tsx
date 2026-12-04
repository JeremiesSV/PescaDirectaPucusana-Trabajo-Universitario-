import { Badge } from './Badge';

export function EstadoBadge({ activo }: { activo: boolean }) {
  return <Badge tono={activo ? 'activo' : 'neutro'}>{activo ? 'Cuenta activa' : 'Cuenta inactiva'}</Badge>;
}
