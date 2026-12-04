import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { Tabla } from '../components/ui/Tabla';
import type { Columna } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { mensaje, mostrarCampos } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { guardarEmbarcacion, listarEmbarcaciones } from '../lib/api/gestion';
import type { DatosEmbarcacion, Embarcacion } from '../lib/api/gestion';

const esquema = z.object({
  nombre: z.string().trim().min(1, 'Ingresa el nombre.').max(120, 'Usa hasta 120 caracteres.'),
  matricula: z.string().trim().min(1, 'Ingresa la matrícula.').max(40, 'Usa hasta 40 caracteres.'),
});
const esquemaBusqueda = z.object({ busqueda: z.string().trim().max(120, 'Usa hasta 120 caracteres.') });

function Formulario({ embarcacion, cancelar, guardar }: {
  embarcacion: Embarcacion | null; cancelar: () => void; guardar: () => void;
}) {
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<DatosEmbarcacion>({
    resolver: zodResolver(esquema), mode: 'onTouched',
    defaultValues: { nombre: embarcacion?.nombre ?? '', matricula: embarcacion?.matricula ?? '' },
  });
  return <Card><h2>{embarcacion ? 'Editar embarcación' : 'Registrar embarcación'}</h2>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(async (datos) => {
      cambiarError('');
      try {
        await guardarEmbarcacion(datos, embarcacion?.id);
        toast.success(embarcacion ? 'Embarcación actualizada.' : 'Embarcación registrada.');
        guardar();
      } catch (fallo) {
        mostrarCampos(fallo, ['nombre', 'matricula'], setError);
        cambiarError(mensaje(fallo));
      }
    })}>
      <Campo id="barco-nombre" etiqueta="Nombre de la embarcación" error={errors.nombre?.message}>
        <Input {...register('nombre')} {...atributosCampo('barco-nombre', errors.nombre?.message)} />
      </Campo>
      <Campo id="barco-matricula" etiqueta="Matrícula" error={errors.matricula?.message}>
        <Input {...register('matricula')} {...atributosCampo('barco-matricula', errors.matricula?.message)} />
      </Campo>
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion"><Button type="submit" disabled={isSubmitting}>Guardar embarcación</Button>
        <Button className="boton-contorno" onClick={cancelar} disabled={isSubmitting}>Cancelar</Button></div>
    </form>
  </Card>;
}

export function Embarcaciones({ administrar }: { administrar: boolean }) {
  const [busqueda, cambiarBusqueda] = useState('');
  const [edicion, cambiarEdicion] = useState<Embarcacion | 'nueva' | null>(null);
  const cargar = useCallback((pagina: number) => listarEmbarcaciones(pagina, busqueda), [busqueda]);
  const consulta = useListado(cargar);
  const { register, handleSubmit, formState: { errors } } = useForm<{ busqueda: string }>({
    resolver: zodResolver(esquemaBusqueda), defaultValues: { busqueda: '' },
  });
  const columnas: Columna<Embarcacion>[] = [
    { titulo: 'Embarcación', contenido: (b) => b.nombre },
    { titulo: 'Matrícula', contenido: (b) => b.matricula },
    { titulo: 'Estado operativo', contenido: (b) => <Badge>{b.estado_operativo}</Badge> },
    administrar ? { titulo: 'ID del propietario', contenido: (b) => b.pescador_id } : {
      titulo: 'Acción', contenido: (b) => <Button className="boton-contorno" aria-label={'Editar ' + b.nombre}
        onClick={() => cambiarEdicion(b)}>Editar</Button>,
    },
  ];
  return <div className="panel">
    <CabeceraPagina seccion={administrar ? 'Administración' : 'Operación pesquera'}
      titulo={administrar ? 'Supervisión de embarcaciones' : 'Mis embarcaciones'} />
    <Card><form className="filtros-gestion" onSubmit={handleSubmit((datos) => {
      cambiarBusqueda(datos.busqueda); consulta.cambiarPagina(1);
    })}>
      <Campo id="buscar-barco" etiqueta="Nombre o matrícula" error={errors.busqueda?.message}>
        <Input id="buscar-barco" type="search" {...register('busqueda')} />
      </Campo>
      <Button type="submit" className="boton-contorno">Buscar</Button>
      {!administrar && <Button onClick={() => cambiarEdicion('nueva')}>Registrar embarcación</Button>}
    </form></Card>
    {edicion && <Formulario key={edicion === 'nueva' ? edicion : edicion.id}
      embarcacion={edicion === 'nueva' ? null : edicion} cancelar={() => cambiarEdicion(null)}
      guardar={() => { cambiarEdicion(null); consulta.recargar(); }} />}
    <Listado consulta={consulta} vacio={busqueda ? 'No hay embarcaciones que coincidan con esta búsqueda.'
      : administrar ? 'Aún no hay embarcaciones registradas.' : 'Aún no has registrado una embarcación.'}>
      {({ items }) => <Tabla titulo="Embarcaciones registradas" filas={items} columnas={columnas} />}
    </Listado>
  </div>;
}
