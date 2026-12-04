import type { ReactNode } from 'react';
import { Button } from './Button';
import { numero } from '../../lib/formato';

export type Columna<T> = { titulo: string; contenido: (fila: T) => ReactNode };

export function Tabla<T extends { id: string }>({ titulo, filas, columnas }: {
  titulo: string; filas: T[]; columnas: Columna<T>[];
}) {
  return <div className="tabla-contenedor" role="region" aria-label={titulo} tabIndex={0}>
    <table className="tabla">
      <caption className="sr-only">{titulo}</caption>
      <thead><tr>{columnas.map(({ titulo }) => <th key={titulo} scope="col">{titulo}</th>)}</tr></thead>
      <tbody>{filas.map((fila) => <tr key={fila.id}>
        {columnas.map(({ titulo, contenido }) => <td key={titulo}>{contenido(fila)}</td>)}
      </tr>)}</tbody>
    </table>
  </div>;
}

export function Paginacion({ pagina, tamano, total, cambiar }: {
  pagina: number; tamano: number; total: number; cambiar: (pagina: number) => void;
}) {
  const paginas = Math.max(1, Math.ceil(total / tamano));
  return <nav className="paginacion" aria-label="Paginación">
    <span aria-live="polite">Página {numero.format(pagina)} de {numero.format(paginas)} · {numero.format(total)} registros</span>
    <div>
      <Button className="boton-contorno" disabled={pagina <= 1} onClick={() => cambiar(pagina - 1)}>Anterior</Button>
      <Button className="boton-contorno" disabled={pagina >= paginas} onClick={() => cambiar(pagina + 1)}>Siguiente</Button>
    </div>
  </nav>;
}
