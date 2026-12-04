import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { requisitosClave } from '../features/auth/esquemas';
import { useSesion } from '../features/auth/Sesion';
import { mensaje, mostrarCampos } from '../features/gestion/formularios';
import { descartarSesion } from '../lib/api/cliente';
import { cambiarContrasena, guardarPerfil } from '../lib/api/gestion';
import type { Usuario } from '../lib/api/tipos';

const perfil = z.object({
  nombre: z.string().trim().min(1, 'Ingresa tu nombre.').max(120, 'Usa hasta 120 caracteres.'),
  correo: z.string().trim().email('Ingresa un correo válido.').max(254, 'Usa hasta 254 caracteres.'),
  telefono: z.string().trim().max(20, 'Usa hasta 20 caracteres.'),
});
type Datos = z.infer<typeof perfil>;
const campos = [
  { id: 'nombre', etiqueta: 'Nombre', auto: 'name' },
  { id: 'correo', etiqueta: 'Correo electrónico', auto: 'email' },
  { id: 'telefono', etiqueta: 'Teléfono (opcional)', auto: 'tel' },
] as const;

function DatosPersonales({ usuario }: { usuario: Usuario }) {
  const { actualizarCuenta } = useSesion();
  const [fallo, cambiarFallo] = useState('');
  const valores = (u: Usuario): Datos => ({ nombre: u.nombre, correo: u.correo, telefono: u.telefono ?? '' });
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<Datos>({
    resolver: zodResolver(perfil), mode: 'onTouched', defaultValues: valores(usuario),
  });
  return <Card><h2>Datos personales</h2>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(async (datos) => {
      cambiarFallo('');
      try {
        const cuenta = await guardarPerfil({ ...datos, telefono: datos.telefono || null });
        actualizarCuenta(cuenta);
        reset(valores(cuenta));
        toast.success('Perfil actualizado.');
      } catch (error) {
        mostrarCampos(error, ['nombre', 'correo', 'telefono'], setError);
        cambiarFallo(mensaje(error));
      }
    })}>
      {campos.map(({ id, etiqueta, auto }) => <Campo key={id} id={id} etiqueta={etiqueta} error={errors[id]?.message}>
        <Input autoComplete={auto} type={id === 'correo' ? 'email' : id === 'telefono' ? 'tel' : 'text'}
          {...register(id)} {...atributosCampo(id, errors[id]?.message)} /></Campo>)}
      {fallo && <EstadoError mensaje={fallo} />}
      <Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Guardando…' : 'Guardar perfil'}</Button>
    </form>
  </Card>;
}

function Contrasena({ admin }: { admin: boolean }) {
  const [fallo, cambiarFallo] = useState('');
  const minimo = admin ? 12 : 10;
  const esquema = z.object({
    contrasena_actual: z.string().min(1, 'Ingresa tu contraseña actual.').max(128, 'Usa hasta 128 caracteres.'),
    contrasena_nueva: z.string().refine(
      (valor) => Array.from(valor).length >= minimo && requisitosClave.every(({ cumple }) => cumple(valor)),
      'La contraseña debe cumplir los requisitos indicados.',
    ),
    confirmar: z.string(),
  }).refine((datos) => datos.contrasena_nueva === datos.confirmar, {
    path: ['confirmar'], message: 'Las contraseñas deben coincidir.',
  });
  type Claves = z.infer<typeof esquema>;
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<Claves>({
    resolver: zodResolver(esquema), mode: 'onTouched',
  });
  const camposClave = [
    { id: 'contrasena_actual', etiqueta: 'Contraseña actual' },
    { id: 'contrasena_nueva', etiqueta: 'Nueva contraseña' },
    { id: 'confirmar', etiqueta: 'Confirma la nueva contraseña' },
  ] as const;
  return <Card><h2>Cambiar contraseña</h2>
    <p>El cambio cerrará todas las sesiones de tu cuenta.</p>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(async ({ contrasena_actual, contrasena_nueva }) => {
      cambiarFallo('');
      try {
        await cambiarContrasena({ contrasena_actual, contrasena_nueva });
        descartarSesion();
        toast.success('Contraseña actualizada. Vuelve a iniciar sesión.');
      } catch (error) {
        mostrarCampos(error, ['contrasena_actual', 'contrasena_nueva'], setError);
        cambiarFallo(mensaje(error));
      }
    })}>
      {camposClave.map(({ id, etiqueta }) => {
        const ayuda = id === 'contrasena_nueva' ? 'Mínimo de ' + minimo + ' caracteres, una letra y un dígito.' : undefined;
        return <Campo key={id} id={id} etiqueta={etiqueta} error={errors[id]?.message} ayuda={ayuda}>
          <Input type="password" autoComplete={id === 'contrasena_actual' ? 'current-password' : 'new-password'}
            {...register(id)} {...atributosCampo(id, errors[id]?.message, Boolean(ayuda))} />
        </Campo>;
      })}
      {fallo && <EstadoError mensaje={fallo} />}
      <Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Cambiando…' : 'Cambiar contraseña'}</Button>
    </form>
  </Card>;
}

export function Perfil() {
  const { usuario } = useSesion();
  if (!usuario) return null;
  return <div className="panel">
    <CabeceraPagina seccion="Cuenta" titulo="Mi perfil" />
    <div className="columnas-gestion"><DatosPersonales key={usuario.id} usuario={usuario} />
      <Contrasena admin={usuario.rol === 'ADMINISTRADOR'} /></div>
  </div>;
}
