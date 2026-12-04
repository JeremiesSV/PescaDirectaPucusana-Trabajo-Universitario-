import { Eye, EyeOff } from 'lucide-react';
import { useState } from 'react';
import type { UseFormRegisterReturn } from 'react-hook-form';
import { Button } from '../../components/ui/Button';
import { atributosCampo, Campo } from '../../components/ui/Campo';
import { Input } from '../../components/ui/Input';

export function CampoContrasena({ campo, error, nueva }: {
  campo: UseFormRegisterReturn; error?: string; nueva?: boolean;
}) {
  const [mostrar, cambiar] = useState(false);
  const Icono = mostrar ? EyeOff : Eye;
  return <Campo id="contrasena" etiqueta="Contraseña" error={error}>
    <div className="control-clave">
      <Input {...campo} {...atributosCampo('contrasena', error)}
        aria-describedby={[nueva && 'requisitos-clave', error && 'contrasena-error'].filter(Boolean).join(' ') || undefined}
        type={mostrar ? 'text' : 'password'} autoComplete={nueva ? 'new-password' : 'current-password'} />
      <Button className="boton-icono" aria-label={mostrar ? 'Ocultar contraseña' : 'Mostrar contraseña'}
        onClick={() => cambiar(!mostrar)}><Icono size={19} aria-hidden /></Button>
    </div>
  </Campo>;
}
