import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { roles } from '../app/roles';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoBadge } from '../components/ui/EstadoBadge';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Tabla } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { mensaje } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { guardarUsuario, listarUsuarios } from '../lib/api/gestion';
import type { Usuario } from '../lib/api/tipos';

const rolesValidos = ['PESCADOR', 'RESTAURANTE', 'ADMINISTRADOR'] as const;
const esquemaFiltro = z.object({
  busqueda: z.string().trim().max(120, 'Usa hasta 120 caracteres.'),
  rol: z.enum(['', ...rolesValidos]),
  activo: z.enum(['', 'true', 'false']),
});
type Filtro = z.infer<typeof esquemaFiltro>;
const inicial: Filtro = { busqueda: '', rol: '', activo: '' };

const esquemaGestion = z.object({
  rol: z.enum(['PESCADOR', 'RESTAURANTE']),
  estado: z.enum(['true', 'false']),
});
type Datos = z.infer<typeof esquemaGestion>;

function EdicionUsuario({ usuario, cerrar, guardar }: { usuario: Usuario; cerrar: () => void; guardar: () => void }) {
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, formState: { isSubmitting } } = useForm<Datos>({
    resolver: zodResolver(esquemaGestion),
    defaultValues: { rol: usuario.rol === 'RESTAURANTE' ? 'RESTAURANTE' : 'PESCADOR', estado: usuario.activo ? 'true' : 'false' },
  });
  return <Card><h2>Gestionar a {usuario.nombre}</h2><p>{usuario.correo}</p>
    <form className="form-gestion" onSubmit={handleSubmit(async ({ rol, estado }) => {
      cambiarError('');
      try {
        await guardarUsuario(usuario.id, { rol, activo: estado === 'true' });
        toast.success('Cuenta actualizada.');
        guardar();
      } catch (fallo) { cambiarError(mensaje(fallo)); }
    })}>
      <Campo id="editar-rol" etiqueta="Rol de la cuenta"><Select id="editar-rol" {...register('rol')}>
        <option value="PESCADOR">Pescador artesanal</option><option value="RESTAURANTE">Restaurante o cevichería</option>
      </Select></Campo>
      <Campo id="editar-estado" etiqueta="Estado de la cuenta"><Select id="editar-estado" {...register('estado')}>
        <option value="true">Activa</option><option value="false">Inactiva</option>
      </Select></Campo>
      <p>Desactivar la cuenta o cambiar su rol cerrará sus sesiones.</p>
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion"><Button type="submit" disabled={isSubmitting}>Guardar cambios</Button>
        <Button className="boton-contorno" onClick={cerrar} disabled={isSubmitting}>Cancelar</Button></div>
    </form>
  </Card>;
}

export function Usuarios() {
  const [filtro, cambiarFiltro] = useState<Filtro>(inicial);
  const [seleccion, cambiarSeleccion] = useState<Usuario | null>(null);
  const cargar = useCallback((pagina: number) =>
    listarUsuarios(pagina, { ...filtro, rol: filtro.rol || undefined }), [filtro]);
  const consulta = useListado(cargar);
  const { register, handleSubmit, formState: { errors } } = useForm<Filtro>({
    resolver: zodResolver(esquemaFiltro), defaultValues: inicial,
  });
  return <div className="panel">
    <CabeceraPagina seccion="Administración" titulo="Gestión de usuarios">
      Consulta las cuentas registradas y administra el acceso de pescadores y restaurantes.
    </CabeceraPagina>
    <Card><form className="filtros-gestion" onSubmit={handleSubmit((datos) => {
      cambiarFiltro(datos); consulta.cambiarPagina(1);
    })}>
      <Campo id="buscar-usuario" etiqueta="Nombre o correo" error={errors.busqueda?.message}>
        <Input id="buscar-usuario" type="search" {...register('busqueda')} />
      </Campo>
      <Campo id="filtrar-rol" etiqueta="Filtrar por rol"><Select id="filtrar-rol" {...register('rol')}>
        <option value="">Todos los roles</option>
        {rolesValidos.map((rol) => <option key={rol} value={rol}>{roles[rol].nombre}</option>)}
      </Select></Campo>
      <Campo id="filtrar-estado" etiqueta="Filtrar por estado"><Select id="filtrar-estado" {...register('activo')}>
        <option value="">Todos los estados</option><option value="true">Activas</option><option value="false">Inactivas</option>
      </Select></Campo>
      <Button type="submit">Buscar</Button>
    </form></Card>
    {seleccion && <EdicionUsuario key={seleccion.id} usuario={seleccion} cerrar={() => cambiarSeleccion(null)}
      guardar={() => { cambiarSeleccion(null); consulta.recargar(); }} />}
    <Listado consulta={consulta} vacio="No hay cuentas que coincidan con esta búsqueda.">
      {({ items }) => <Tabla titulo="Usuarios registrados" filas={items} columnas={[
        { titulo: 'Nombre', contenido: (u) => <><strong>{u.nombre}</strong><br />{u.correo}</> },
        { titulo: 'Rol', contenido: (u) => roles[u.rol].nombre },
        { titulo: 'Estado', contenido: (u) => <EstadoBadge activo={u.activo} /> },
        { titulo: 'Acción', contenido: (u) => u.rol === 'ADMINISTRADOR' ? 'Cuenta protegida'
          : <Button className="boton-contorno" aria-label={'Gestionar a ' + u.nombre} onClick={() => cambiarSeleccion(u)}>Gestionar</Button> },
      ]} />}
    </Listado>
  </div>;
}
