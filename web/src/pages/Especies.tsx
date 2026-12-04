import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { z } from 'zod';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { Card } from '../components/ui/Card';
import { EstadoError } from '../components/ui/EstadoError';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Tabla } from '../components/ui/Tabla';
import { Listado } from '../features/gestion/Listado';
import { mensaje, mostrarCampos } from '../features/gestion/formularios';
import { useListado } from '../features/gestion/useListado';
import { guardarEspecie, guardarRestriccion, listarEspecies, listarRestricciones } from '../lib/api/desembarque';
import type { Especie, Restriccion } from '../lib/api/desembarque';

const texto = z.string().trim().min(1, 'Completa este campo.').max(120, 'Usa hasta 120 caracteres.');
const especieDatos = z.object({ nombre: texto, categoria: texto, activa: z.enum(['true', 'false']) });
const filtros = z.object({
  busqueda: z.string().trim().max(120, 'Usa hasta 120 caracteres.'),
  activa: z.enum(['', 'true', 'false']),
});
const periodo = z.object({
  fecha_inicio: z.iso.date('Elige una fecha de inicio válida.'),
  fecha_fin: z.iso.date('Elige una fecha de fin válida.'),
  motivo: z.string().trim().min(1, 'Ingresa el motivo.').max(500, 'Usa hasta 500 caracteres.'),
}).refine((dato) => dato.fecha_inicio <= dato.fecha_fin, {
  path: ['fecha_fin'], message: 'La fecha de fin debe ser igual o posterior al inicio.',
});
const fechaCivil = new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeZone: 'UTC' });

function EditarEspecie({ especie, cerrar, guardado }: { especie: Especie | null; cerrar: () => void; guardado: () => void }) {
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<z.infer<typeof especieDatos>>({
    resolver: zodResolver(especieDatos), defaultValues: {
      nombre: especie?.nombre ?? '', categoria: especie?.categoria ?? '', activa: especie?.activa === false ? 'false' : 'true',
    },
  });
  return <Card><h2>{especie ? 'Editar especie' : 'Registrar especie'}</h2>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(async ({ activa, ...datos }) => {
      cambiarError('');
      try {
        await guardarEspecie({ ...datos, activa: activa === 'true' }, especie?.id);
        toast.success('Especie guardada.'); guardado();
      } catch (fallo) {
        mostrarCampos(fallo, ['nombre', 'categoria', 'activa'], setError);
        cambiarError(mensaje(fallo));
      }
    })}>
      <Campo id="nombre-especie" etiqueta="Nombre de la especie" error={errors.nombre?.message}>
        <Input {...register('nombre')} {...atributosCampo('nombre-especie', errors.nombre?.message)} />
      </Campo>
      <Campo id="categoria-especie" etiqueta="Categoría" error={errors.categoria?.message}>
        <Input {...register('categoria')} {...atributosCampo('categoria-especie', errors.categoria?.message)} />
      </Campo>
      <Campo id="activa-especie" etiqueta="Estado">
        <Select id="activa-especie" {...register('activa')}><option value="true">Activa</option><option value="false">Inactiva</option></Select>
      </Campo>
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion"><Button type="submit" disabled={isSubmitting}>Guardar especie</Button>
        <Button className="boton-contorno" onClick={cerrar} disabled={isSubmitting}>Cancelar</Button></div>
    </form>
  </Card>;
}

function EditarRestriccion({ especie, actual, cerrar, guardado }: {
  especie: Especie; actual: Restriccion | null; cerrar: () => void; guardado: () => void;
}) {
  const [error, cambiarError] = useState('');
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<z.infer<typeof periodo>>({
    resolver: zodResolver(periodo), defaultValues: {
      fecha_inicio: actual?.fecha_inicio ?? '', fecha_fin: actual?.fecha_fin ?? '', motivo: actual?.motivo ?? '',
    },
  });
  return <Card><h3>{actual ? 'Editar restricción' : 'Registrar restricción'}</h3>
    <form className="form-gestion" noValidate onSubmit={handleSubmit(async (datos) => {
      cambiarError('');
      try {
        await guardarRestriccion(especie.id, datos, actual?.id); toast.success('Restricción guardada.'); guardado();
      } catch (fallo) {
        mostrarCampos(fallo, ['fecha_inicio', 'fecha_fin', 'motivo'], setError);
        cambiarError(mensaje(fallo));
      }
    })}>
      {(['fecha_inicio', 'fecha_fin'] as const).map((campo) =>
        <Campo key={campo} id={campo} etiqueta={campo === 'fecha_inicio' ? 'Fecha de inicio' : 'Fecha de fin'}
          error={errors[campo]?.message}><Input type="date" {...register(campo)} {...atributosCampo(campo, errors[campo]?.message)} /></Campo>)}
      <Campo id="motivo" etiqueta="Motivo" error={errors.motivo?.message}>
        <textarea className="control" rows={3} {...register('motivo')} {...atributosCampo('motivo', errors.motivo?.message)} />
      </Campo>
      {error && <EstadoError mensaje={error} />}
      <div className="acciones-gestion"><Button type="submit" disabled={isSubmitting}>Guardar restricción</Button>
        <Button className="boton-contorno" onClick={cerrar} disabled={isSubmitting}>Cancelar</Button></div>
    </form>
  </Card>;
}

function Restricciones({ especie, cerrar }: { especie: Especie; cerrar: () => void }) {
  const [vigente, cambiarVigente] = useState('');
  const [edicion, cambiarEdicion] = useState<Restriccion | 'nueva' | null>(null);
  const cargar = useCallback((p: number) => listarRestricciones(p, especie.id, vigente), [especie.id, vigente]);
  const consulta = useListado(cargar);
  return <section className="panel" aria-label="Restricciones de la especie">
    <Card><h2>Restricciones de {especie.nombre}</h2>
      <p>Registro operativo de la plataforma. La vigencia indicada corresponde al periodo ingresado.</p>
      <div className="filtros-gestion form-gestion">
        <Campo id="filtrar-vigencia" etiqueta="Vigencia"><Select id="filtrar-vigencia" value={vigente}
          onChange={(evento) => { cambiarVigente(evento.target.value); consulta.cambiarPagina(1); }}>
          <option value="">Todos los periodos</option><option value="true">Vigentes</option><option value="false">Fuera de vigencia</option>
        </Select></Campo>
        <Button onClick={() => cambiarEdicion('nueva')}>Registrar restricción</Button>
        <Button className="boton-contorno" onClick={cerrar}>Volver a especies</Button>
      </div>
    </Card>
    {edicion && <EditarRestriccion key={edicion === 'nueva' ? edicion : edicion.id}
      especie={especie} actual={edicion === 'nueva' ? null : edicion} cerrar={() => cambiarEdicion(null)}
      guardado={() => { cambiarEdicion(null); consulta.recargar(); }} />}
    <Listado consulta={consulta} vacio="No hay restricciones para este filtro.">
      {({ items }) => <Tabla titulo="Restricciones registradas" filas={items} columnas={[
        { titulo: 'Periodo', contenido: (r) => fechaCivil.format(new Date(r.fecha_inicio)) + ' – ' + fechaCivil.format(new Date(r.fecha_fin)) },
        { titulo: 'Motivo', contenido: (r) => r.motivo },
        { titulo: 'Vigencia', contenido: (r) => <Badge tono={r.vigente ? 'activo' : 'neutro'}>{r.vigente ? 'Vigente en el registro' : 'Fuera de vigencia'}</Badge> },
        { titulo: 'Acción', contenido: (r) => <Button className="boton-contorno" onClick={() => cambiarEdicion(r)}>Editar periodo</Button> },
      ]} />}
    </Listado>
  </section>;
}

export function Especies() {
  const [filtro, cambiarFiltro] = useState<z.infer<typeof filtros>>({ busqueda: '', activa: '' });
  const [edicion, cambiarEdicion] = useState<Especie | 'nueva' | null>(null);
  const [seleccion, cambiarSeleccion] = useState<Especie | null>(null);
  const cargar = useCallback((p: number) => listarEspecies(p, filtro.busqueda, filtro.activa), [filtro]);
  const consulta = useListado(cargar);
  const { register, handleSubmit, formState: { errors } } = useForm<z.infer<typeof filtros>>({
    resolver: zodResolver(filtros), defaultValues: { busqueda: '', activa: '' },
  });
  return <div className="panel">
    <CabeceraPagina seccion="Administración" titulo="Especies y restricciones" />
    {seleccion ? <Restricciones key={seleccion.id} especie={seleccion} cerrar={() => cambiarSeleccion(null)} /> : <>
      <Card><form className="filtros-gestion" onSubmit={handleSubmit((datos) => { cambiarFiltro(datos); consulta.cambiarPagina(1); })}>
        <Campo id="buscar-especie" etiqueta="Nombre o categoría" error={errors.busqueda?.message}>
          <Input type="search" {...register('busqueda')} {...atributosCampo('buscar-especie', errors.busqueda?.message)} />
        </Campo>
        <Campo id="filtrar-especie" etiqueta="Estado de la especie"><Select id="filtrar-especie" {...register('activa')}>
          <option value="">Todos los estados</option><option value="true">Activas</option><option value="false">Inactivas</option>
        </Select></Campo>
        <Button type="submit" className="boton-contorno">Buscar</Button>
        <Button onClick={() => cambiarEdicion('nueva')}>Registrar especie</Button>
      </form></Card>
      {edicion && <EditarEspecie key={edicion === 'nueva' ? edicion : edicion.id}
        especie={edicion === 'nueva' ? null : edicion} cerrar={() => cambiarEdicion(null)}
        guardado={() => { cambiarEdicion(null); consulta.recargar(); }} />}
      <Listado consulta={consulta} vacio="No hay especies para este filtro.">
        {({ items }) => <Tabla titulo="Especies registradas" filas={items} columnas={[
          { titulo: 'Nombre', contenido: (e) => e.nombre },
          { titulo: 'Categoría', contenido: (e) => e.categoria },
          { titulo: 'Estado', contenido: (e) => <Badge tono={e.activa ? 'activo' : 'neutro'}>{e.activa ? 'Activa' : 'Inactiva'}</Badge> },
          { titulo: 'Acciones', contenido: (e) => <div className="acciones-gestion">
            <Button className="boton-contorno" onClick={() => cambiarEdicion(e)}>Editar</Button>
            <Button className="boton-contorno" onClick={() => { cambiarEdicion(null); cambiarSeleccion(e); }}>Ver restricciones</Button>
          </div> },
        ]} />}
      </Listado>
    </>}
  </div>;
}
