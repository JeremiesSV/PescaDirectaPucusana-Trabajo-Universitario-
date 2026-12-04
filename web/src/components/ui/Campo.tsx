import type { ReactNode } from 'react';

export function Campo({ id, etiqueta, error, ayuda, children }: {
  id: string; etiqueta: string; error?: string; ayuda?: string; children: ReactNode;
}) {
  return <div className="campo">
    <label htmlFor={id}>{etiqueta}</label>
    {children}
    {ayuda && <p id={id + '-ayuda'} className="texto-secundario">{ayuda}</p>}
    {error && <p id={id + '-error'} className="mensaje-error" role="alert">{error}</p>}
  </div>;
}
export function atributosCampo(id: string, error?: string, ayuda?: boolean) {
  const descripciones = [ayuda && id + '-ayuda', error && id + '-error'].filter(Boolean).join(' ');
  return { id, 'aria-invalid': Boolean(error), 'aria-describedby': descripciones || undefined };
}
