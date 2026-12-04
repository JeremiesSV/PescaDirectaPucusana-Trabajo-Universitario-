import { zodResolver } from '@hookform/resolvers/zod';
import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Button } from '../../components/ui/Button';
import { atributosCampo, Campo } from '../../components/ui/Campo';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import type { DatosConexion, DatosNodo, NodoLogistico } from '../../lib/api/logistica';

const decimal = (maximo: number, minimo: number, decimales: number) => z.string().trim()
  .regex(new RegExp('^-?\\d+(\\.\\d{1,' + decimales + '})?$'), 'Introduce un número decimal válido.')
  .refine(v => Number(v) >= minimo && Number(v) <= maximo, 'El valor está fuera del rango permitido.');
const nodoSchema = z.object({
  nombre: z.string().trim().min(1, 'Introduce el nombre.').max(200),
  zona: z.string().trim().min(1, 'Introduce la zona.').max(100),
  latitud: decimal(90, -90, 6), longitud: decimal(180, -180, 6),
});
const conexionSchema = z.object({
  origen_id: z.string().min(1, 'Selecciona el origen.'), destino_id: z.string().min(1, 'Selecciona el destino.'),
  distancia_km: decimal(999999999.999, 0, 3),
}).refine(v => v.origen_id !== v.destino_id, { path: ['destino_id'], message: 'Selecciona un nodo distinto.' });
const nodoVacio: DatosNodo = { nombre: '', zona: '', latitud: '', longitud: '' };
const conexionVacia: DatosConexion = { origen_id: '', destino_id: '', distancia_km: '' };

export function FormularioNodo({ nodo, ocupado, cancelar, guardar }: {
  nodo?: NodoLogistico; ocupado: boolean; cancelar: () => void; guardar: (datos: DatosNodo) => Promise<void>;
}) {
  const { register, handleSubmit, reset, formState: { errors } } = useForm<DatosNodo>({ resolver: zodResolver(nodoSchema), defaultValues: nodoVacio });
  useEffect(() => reset(nodo ?? nodoVacio), [nodo, reset]);
  return <Card><form onSubmit={handleSubmit(guardar)}>
    <h2>{nodo ? 'Editar nodo' : 'Nuevo nodo'}</h2>
    {(['nombre', 'zona', 'latitud', 'longitud'] as const).map((campo, i) =>
      <Campo key={campo} id={campo} etiqueta={['Nombre', 'Zona', 'Latitud', 'Longitud'][i]} error={errors[campo]?.message}>
        <Input {...atributosCampo(campo, errors[campo]?.message)} {...register(campo)} />
      </Campo>)}
    <div className="acciones-gestion form-gestion"><Button disabled={ocupado}>Guardar nodo</Button>
      {nodo && <Button type="button" className="boton-contorno" onClick={cancelar}>Cancelar edición</Button>}
    </div>
  </form></Card>;
}

export function FormularioConexion({ conexion, nodos, ocupado, guardar }: {
  conexion?: DatosConexion; nodos: NodoLogistico[]; ocupado: boolean; guardar: (datos: DatosConexion) => Promise<void>;
}) {
  const { register, handleSubmit, reset, formState: { errors } } = useForm<DatosConexion>({ resolver: zodResolver(conexionSchema), defaultValues: conexionVacia });
  useEffect(() => reset(conexion ?? conexionVacia), [conexion, reset]);
  return <Card><form onSubmit={handleSubmit(guardar)}>
    <h2>{conexion ? 'Editar distancia' : 'Nueva conexión'}</h2>
    {(['origen_id', 'destino_id'] as const).map((campo, i) =>
      <Campo key={campo} id={campo} etiqueta={i === 0 ? 'Origen' : 'Destino'} error={errors[campo]?.message}>
        <Select {...atributosCampo(campo, errors[campo]?.message)} {...register(campo)}><option value="">Selecciona un nodo</option>
          {nodos.map(n => <option key={n.id} value={n.id}>{n.nombre}</option>)}
        </Select>
      </Campo>)}
    <Campo id="distancia_km" etiqueta="Distancia en kilómetros" error={errors.distancia_km?.message}>
      <Input {...atributosCampo('distancia_km', errors.distancia_km?.message)} inputMode="decimal" {...register('distancia_km')} />
    </Campo>
    <Button disabled={ocupado}>Guardar conexión</Button>
  </form></Card>;
}
