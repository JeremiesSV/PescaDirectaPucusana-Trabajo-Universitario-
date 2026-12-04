import * as Dialog from '@radix-ui/react-dialog';
import { LogOut, Menu, PanelLeftClose, PanelLeftOpen, X } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { roles } from '../../app/roles';
import { useSesion } from '../../features/auth/Sesion';
import type { Usuario } from '../../lib/api/tipos';
import { Button } from './Button';
import { DialogoConfirmacion } from './DialogoConfirmacion';
import { EstadoError } from './EstadoError';
import { CampanaNotificaciones } from './CampanaNotificaciones';
import { Sidebar } from './Sidebar';

export function Topbar({ usuario, compacta, alternar }: { usuario: Usuario; compacta: boolean; alternar: () => void }) {
  const { salir } = useSesion();
  const navegar = useNavigate();
  const [menu, cambiarMenu] = useState(false);
  const [confirmacion, cambiarConfirmacion] = useState(false);
  const [ocupado, cambiarOcupado] = useState(false);
  const [fallo, cambiarFallo] = useState(false);
  const IconoPanel = compacta ? PanelLeftOpen : PanelLeftClose;

  async function confirmarSalida() {
    cambiarOcupado(true);
    cambiarFallo(false);
    try {
      await salir();
      navegar('/iniciar-sesion', { replace: true });
      toast.success('Sesión cerrada');
    } catch {
      cambiarFallo(true);
    } finally {
      cambiarOcupado(false);
    }
  }

  return <header className="topbar">
    <Dialog.Root open={menu} onOpenChange={cambiarMenu}>
      <Dialog.Trigger asChild><Button className="boton-icono menu-movil" aria-label="Abrir menú">
        <Menu size={22} aria-hidden />
      </Button></Dialog.Trigger>
      <Dialog.Portal><Dialog.Overlay className="velo" />
        <Dialog.Content className="drawer" aria-describedby={undefined}>
          <Dialog.Title className="sr-only">Menú del panel</Dialog.Title>
          <Dialog.Close asChild><Button className="boton-icono cerrar-menu" aria-label="Cerrar menú">
            <X size={21} aria-hidden />
          </Button></Dialog.Close>
          <Sidebar rol={usuario.rol} cerrar={() => cambiarMenu(false)} />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
    <Button className="boton-icono menu-escritorio" onClick={alternar} aria-controls="sidebar-escritorio"
      aria-expanded={!compacta} aria-label={compacta ? 'Expandir menú' : 'Contraer menú'}>
      <IconoPanel size={22} aria-hidden />
    </Button>
    <div className="topbar-cuenta"><span className="avatar" aria-hidden>{Array.from(usuario.nombre)[0]?.toLocaleUpperCase('es-PE')}</span>
      <div><strong>{usuario.nombre}</strong><small>{roles[usuario.rol].nombre}</small></div>
    </div>
    <CampanaNotificaciones ruta={roles[usuario.rol].ruta + '/notificaciones'} />
    <DialogoConfirmacion disparador={<Button className="boton-contorno salir-boton" aria-label="Cerrar sesión">
      <LogOut size={18} aria-hidden /><span>Salir</span>
    </Button>} abierto={confirmacion} cambiar={(abierto) => { cambiarConfirmacion(abierto); cambiarFallo(false); }}
      titulo="¿Cerrar sesión?" descripcion="Para volver a tu panel tendrás que iniciar sesión de nuevo."
      ocupado={ocupado} confirmar={() => void confirmarSalida()}>
      {fallo && <EstadoError mensaje="No se pudo confirmar el cierre de sesión. Inténtalo de nuevo." />}
    </DialogoConfirmacion>
  </header>;
}
