import { Bell } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { actualizarCampana, contadorNotificaciones } from '../../lib/api/notificaciones';

export function CampanaNotificaciones({ ruta }: { ruta: string }) {
  const [pendientes, cambiar] = useState<number | 'error' | null>(null);
  useEffect(() => {
    let vigente = true;
    let consultando = false;
    let repetir = false;
    async function cargar() {
      if (consultando) { repetir = true; return; }
      consultando = true;
      do {
        repetir = false;
        try {
          const conteo = await contadorNotificaciones();
          if (vigente) cambiar(Number.isInteger(conteo?.pendientes) ? conteo.pendientes : 'error');
        } catch {
          if (vigente) cambiar('error');
        }
      } while (vigente && repetir);
      consultando = false;
    }
    const iniciar = window.setTimeout(() => void cargar(), 750);
    const periodo = window.setInterval(() => void cargar(), 30000);
    const refrescar = () => void cargar();
    window.addEventListener('focus', refrescar);
    window.addEventListener(actualizarCampana, refrescar);
    return () => {
      vigente = false;
      window.clearTimeout(iniciar); window.clearInterval(periodo);
      window.removeEventListener('focus', refrescar);
      window.removeEventListener(actualizarCampana, refrescar);
    };
  }, [ruta]);
  const hay = typeof pendientes === 'number' && pendientes > 0;
  const etiqueta = hay ? 'Notificaciones, ' + pendientes + ' sin leer' :
    pendientes === 'error' ? 'Notificaciones, contador no disponible' : 'Notificaciones';
  return <Link className="boton boton-icono campana-notificaciones" to={ruta} aria-label={etiqueta} title={etiqueta}>
    <Bell size={20} aria-hidden />
    {hay && <span className="contador-notificaciones" aria-hidden>{pendientes > 99 ? '99+' : pendientes}</span>}
  </Link>;
}
