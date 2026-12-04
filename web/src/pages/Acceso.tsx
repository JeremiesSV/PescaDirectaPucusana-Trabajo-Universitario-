import { zodResolver } from '@hookform/resolvers/zod';
import { Anchor, Check, Circle } from 'lucide-react';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { useForm } from 'react-hook-form';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { roles } from '../app/roles';
import { Button } from '../components/ui/Button';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Skeleton } from '../components/ui/Skeleton';
import { CampoContrasena } from '../features/auth/CampoContrasena';
import { esquemaIngreso, esquemaRegistro, requisitosClave } from '../features/auth/esquemas';
import type { DatosRegistro } from '../features/auth/esquemas';
import { useSesion } from '../features/auth/Sesion';
import { ErrorApi } from '../lib/api/cliente';
import { registrar } from '../lib/api/cuentas';
import type { Credenciales } from '../lib/api/tipos';

const mensajeError = (error: unknown) => error instanceof ErrorApi
  ? error.message : 'Ocurrió un error. Inténtalo de nuevo.';

export function Acceso({ registro }: { registro: boolean }) {
  const { estado, usuario } = useSesion();
  if (usuario) return <Navigate to="/app" replace />;
  if (estado === 'cargando') return <div className="ancho seccion-publica"><Skeleton mensaje="Comprobando sesión…" /></div>;
  return <div className="ancho acceso">
    <aside className="acceso-lateral"><Anchor size={32} aria-hidden />
      <p className="sobrelinea">Pesca Directa Pucusana</p>
      <h2>El puerto es nuestro punto de encuentro.</h2>
      <p>Acceso para pescadores artesanales, restaurantes y cevicherías de la comunidad de Pucusana.</p>
    </aside>
    <section className="acceso-formulario" aria-labelledby="titulo-acceso">
      <h1 id="titulo-acceso">{registro ? 'Crea tu cuenta' : 'Iniciar sesión'}</h1>
      <p className="texto-secundario">{registro ? 'Elige el tipo de cuenta que necesitas.' : 'Ingresa con el correo de tu cuenta.'}</p>
      {registro ? <FormularioRegistro /> : <FormularioIngreso />}
    </section>
  </div>;
}

function FormularioIngreso() {
  const { entrar } = useSesion();
  const navegar = useNavigate();
  const ubicacion = useLocation();
  const registrada = ubicacion.state?.registro === true;
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } =
    useForm<Credenciales>({ resolver: zodResolver(esquemaIngreso), mode: 'onTouched' });

  return <form noValidate onSubmit={handleSubmit(async (datos) => {
    cambiarError('');
    try {
      const usuario = await entrar(datos);
      navegar(roles[usuario.rol].ruta, { replace: true });
    } catch (fallo) {
      if (fallo instanceof ErrorApi) fallo.detalles.forEach(({ campo, mensaje }) => {
        if (campo === 'correo' || campo === 'contrasena') setError(campo, { message: mensaje });
      });
      cambiarError(mensajeError(fallo));
    }
  })}>
    {registrada && <p className="mensaje-exito" role="status">Cuenta creada. Ya puedes iniciar sesión.</p>}
    <Campo id="correo" etiqueta="Correo electrónico" error={errors.correo?.message}>
      <Input type="email" autoComplete="username" {...register('correo')} {...atributosCampo('correo', errors.correo?.message)} />
    </Campo>
    <CampoContrasena campo={register('contrasena')} error={errors.contrasena?.message} />
    {error && <EstadoError mensaje={error} />}
    <Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Ingresando…' : 'Iniciar sesión'}</Button>
    <p className="texto-secundario">¿Aún no tienes una cuenta? <Link to="/registro">Crear cuenta</Link></p>
  </form>;
}

const camposRegistro = new Set(['nombre', 'correo', 'contrasena', 'rol', 'telefono']);

function FormularioRegistro() {
  const navegar = useNavigate();
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, watch, setError, formState: { errors, isSubmitting } } =
    useForm<DatosRegistro>({
      resolver: zodResolver(esquemaRegistro), mode: 'onTouched',
      defaultValues: { rol: 'PESCADOR', telefono: '', contrasena: '' },
    });
  const clave = watch('contrasena');
  const enviar = handleSubmit(async (datos) => {
    cambiarError('');
    try {
      await registrar({ ...datos, telefono: datos.telefono || null });
      toast.success('Cuenta creada');
      navegar('/iniciar-sesion', { replace: true, state: { registro: true } });
    } catch (fallo) {
      if (fallo instanceof ErrorApi) fallo.detalles.forEach(({ campo, mensaje }) => {
        if (camposRegistro.has(campo)) setError(campo as keyof DatosRegistro, { message: mensaje });
      });
      cambiarError(mensajeError(fallo));
    }
  });
  return <form noValidate onSubmit={(evento: FormEvent<HTMLFormElement>) => void enviar(evento)}>
    <Campo id="rol" etiqueta="Tipo de cuenta" error={errors.rol?.message}>
      <Select {...register('rol')} {...atributosCampo('rol', errors.rol?.message)}>
        <option value="PESCADOR">Pescador artesanal</option>
        <option value="RESTAURANTE">Restaurante o cevichería</option>
      </Select>
    </Campo>
    <Campo id="nombre" etiqueta="Nombre" error={errors.nombre?.message}>
      <Input autoComplete="name" {...register('nombre')} {...atributosCampo('nombre', errors.nombre?.message)} />
    </Campo>
    <Campo id="correo" etiqueta="Correo electrónico" error={errors.correo?.message}>
      <Input type="email" autoComplete="email" {...register('correo')} {...atributosCampo('correo', errors.correo?.message)} />
    </Campo>
    <Campo id="telefono" etiqueta="Teléfono (opcional)" error={errors.telefono?.message}>
      <Input type="tel" autoComplete="tel" {...register('telefono')} {...atributosCampo('telefono', errors.telefono?.message)} />
    </Campo>
    <CampoContrasena campo={register('contrasena')} error={errors.contrasena?.message} nueva />
    <ul className="requisitos" id="requisitos-clave" aria-live="polite">
      {requisitosClave.map(({ texto, cumple }) => {
        const valido = cumple(clave);
        const Icono = valido ? Check : Circle;
        return <li key={texto}><Icono size={15} aria-hidden /><span className="sr-only">{valido ? 'Cumplido. ' : 'Pendiente. '}</span>{texto}</li>;
      })}
    </ul>
    {error && <EstadoError mensaje={error} />}
    <Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Creando cuenta…' : 'Crear cuenta'}</Button>
    <p className="texto-secundario">¿Ya tienes cuenta? <Link to="/iniciar-sesion">Iniciar sesión</Link></p>
  </form>;
}
