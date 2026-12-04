export function Skeleton({ mensaje = 'Cargando información…' }: { mensaje?: string }) {
  return <div className="carga" role="status">
    <span>{mensaje}</span><span className="esqueleto" aria-hidden />
  </div>;
}
