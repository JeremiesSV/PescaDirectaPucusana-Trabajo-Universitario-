import { useEffect, useState } from 'react';
import type { Pagina } from '../../lib/api/gestion';

type Estado<R> = { estado: 'cargando' } | { estado: 'error' } | { estado: 'listo'; datos: R };

export function useListado<R extends Pagina<unknown>>(cargar: (pagina: number) => Promise<R>) {
  const [pagina, cambiarPagina] = useState(1);
  const [intento, cambiarIntento] = useState(0);
  const [resultado, cambiar] = useState<Estado<R>>({ estado: 'cargando' });
  useEffect(() => {
    let vigente = true;
    cambiar({ estado: 'cargando' });
    void cargar(pagina).then(
      (datos) => {
        if (!vigente) return;
        const ultima = Math.max(1, Math.ceil(datos.total / datos.tamano));
        if (pagina > ultima) cambiarPagina(ultima);
        else cambiar({ estado: 'listo', datos });
      },
      () => { if (vigente) cambiar({ estado: 'error' }); },
    );
    return () => { vigente = false; };
  }, [cargar, pagina, intento]);
  return { resultado, cambiarPagina, recargar: () => cambiarIntento((valor) => valor + 1) };
}
