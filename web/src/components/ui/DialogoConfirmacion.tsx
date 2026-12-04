import * as Dialog from '@radix-ui/react-dialog';
import type { ReactNode } from 'react';
import { Button } from './Button';

export function DialogoConfirmacion({ disparador, abierto, cambiar, titulo, descripcion, confirmar, ocupado, children }: {
  disparador: ReactNode; abierto: boolean; cambiar: (abierto: boolean) => void;
  titulo: string; descripcion: string; confirmar: () => void; ocupado: boolean; children?: ReactNode;
}) {
  return <Dialog.Root open={abierto} onOpenChange={(valor) => { if (!ocupado) cambiar(valor); }}>
    <Dialog.Trigger asChild>{disparador}</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="velo" />
      <Dialog.Content className="dialogo" aria-busy={ocupado}>
        <Dialog.Title>{titulo}</Dialog.Title>
        <Dialog.Description>{descripcion}</Dialog.Description>
        {children}
        <div className="acciones-dialogo">
          <Dialog.Close asChild><Button className="boton-contorno" disabled={ocupado}>Cancelar</Button></Dialog.Close>
          <Button className="boton-peligro" onClick={confirmar} disabled={ocupado}>
            {ocupado ? 'Cerrando sesión…' : 'Cerrar sesión'}
          </Button>
        </div>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
