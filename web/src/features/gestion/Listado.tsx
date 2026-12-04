import type { ReactNode } from 'react';
import { EstadoError } from '../../components/ui/EstadoError';
import { EstadoVacio } from '../../components/ui/EstadoVacio';
import { Skeleton } from '../../components/ui/Skeleton';
import { Paginacion } from '../../components/ui/Tabla';
import type { Pagina } from '../../lib/api/gestion';
import type { useListado } from './useListado';

export function Listado<T>({ consulta, vacio, children }: {
  consulta: ReturnType<typeof useListado<Pagina<T>>>;
  vacio: string;
  children: (datos: Pagina<T>) => ReactNode;
}) {
  const { resultado, recargar, cambiarPagina } = consulta;
  if (resultado.estado === 'cargando') return <Skeleton />;
  if (resultado.estado === 'error') return <EstadoError mensaje="No se pudo cargar el listado." reintentar={recargar} />;
  const datos = resultado.datos;
  if (!datos.total) return <EstadoVacio titulo="Sin resultados" mensaje={vacio} />;
  return <>{children(datos)}<Paginacion {...datos} cambiar={cambiarPagina} /></>;
}
