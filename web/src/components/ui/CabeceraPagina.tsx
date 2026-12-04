import type { ReactNode } from 'react';

export function CabeceraPagina({ seccion, titulo, children }: {
  seccion: string; titulo: string; children?: ReactNode;
}) {
  return <header className="cabecera-pagina"><p className="sobrelinea">{seccion}</p>
    <h1>{titulo}</h1>{children && <p>{children}</p>}
  </header>;
}
