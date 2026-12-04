import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Tabla } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { useListado } from '../features/gestion/useListado';
import { listarAuditoria } from '../lib/api/gestion';

const fechaHora = new Intl.DateTimeFormat('es-PE', {
  dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Lima',
});
const acciones: Record<string, string> = {
  PERFIL_ACTUALIZADO: 'Perfil actualizado',
  CONTRASENA_CAMBIADA: 'Contraseña cambiada',
  ROL_CAMBIADO: 'Rol cambiado',
  CUENTA_ACTIVADA: 'Cuenta activada',
  CUENTA_DESACTIVADA: 'Cuenta desactivada',
  EMBARCACION_REGISTRADA: 'Embarcación registrada',
  EMBARCACION_ACTUALIZADA: 'Embarcación actualizada',
  TURNO_SOLICITADO: 'Turno solicitado',
  TURNO_AVANZADO: 'Estado del turno actualizado',
  PEDIDO_ESTADO_ACTUALIZADO: 'Estado del pedido actualizado',
  LOTE_REGISTRADO: 'Lote registrado',
  LOTE_PUBLICADO: 'Lote publicado',
  LOTE_RETIRADO: 'Lote retirado',
  LOTE_AGOTADO: 'Lote agotado',
  INVENTARIO_AJUSTADO: 'Inventario ajustado',
  ESPECIE_REGISTRADA: 'Especie registrada',
  ESPECIE_ACTUALIZADA: 'Especie actualizada',
  RESTRICCION_REGISTRADA: 'Restricción registrada',
  RESTRICCION_ACTUALIZADA: 'Restricción actualizada',
};

export function Auditoria() {
  const consulta = useListado(listarAuditoria);
  return <div className="panel">
    <CabeceraPagina seccion="Administración" titulo="Auditoría">
      Historial de cambios en perfiles, cuentas y embarcaciones.
    </CabeceraPagina>
    <Listado consulta={consulta} vacio="Aún no hay acciones auditadas.">
      {({ items }) => <Tabla titulo="Registro de auditoría" filas={items} columnas={[
        { titulo: 'Fecha (Lima)', contenido: (r) => fechaHora.format(new Date(r.fecha)) },
        { titulo: 'Acción', contenido: (r) => <><strong>{acciones[r.accion] ?? r.accion}</strong><br />{r.descripcion}</> },
        { titulo: 'ID del responsable', contenido: (r) => r.usuario_id },
        { titulo: 'Entidad afectada', contenido: (r) => <>{({ USUARIO: 'Usuario', EMBARCACION: 'Embarcación', TURNO: 'Turno', ESPECIE: 'Especie', RESTRICCION: 'Restricción', LOTE: 'Lote', PEDIDO: 'Pedido' }[r.tipo_entidad] ?? r.tipo_entidad)}<br />{r.entidad_id}</> },
      ]} />}
    </Listado>
  </div>;
}
