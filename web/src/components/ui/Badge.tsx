import type { ReactNode } from 'react';

export function Badge({ children, tono = 'neutro' }: {
  children: ReactNode; tono?: 'neutro' | 'activo' | 'pendiente';
}) {
  return <span className={'insignia insignia-' + tono}>{children}</span>;
}
