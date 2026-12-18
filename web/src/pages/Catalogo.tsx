import { zodResolver } from '@hookform/resolvers/zod';
import { Fish, ShipWheel } from 'lucide-react';
import { useCallback, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useSesion } from '../features/auth/Sesion';
import type { Oferta } from '../lib/api/lotes';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { CabeceraPagina } from '../components/ui/CabeceraPagina';
import { atributosCampo, Campo } from '../components/ui/Campo';
import { Card } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { FotoEspecie } from '../components/ui/FotoEspecie';
import { decimalPositivo, kg, soles } from '../features/gestion/decimales';
import { Listado } from '../features/gestion/Listado';
import { useListado } from '../features/gestion/useListado';
import { catalogo } from '../lib/api/lotes';

const opcional = (enteros: number, decimales: number) => z.union([z.literal(''), decimalPositivo(enteros, decimales)]);
const filtros = z.object({
  busqueda: z.string().trim().max(120, 'Usa hasta 120 caracteres.'),
  especie: z.string().trim().max(120, 'Usa hasta 120 caracteres.'),
  precio_minimo: opcional(10, 2), precio_maximo: opcional(10, 2), disponible_minimo: opcional(9, 3),
}).refine((f) => !f.precio_minimo || !f.precio_maximo || Number(f.precio_minimo) <= Number(f.precio_maximo), {
  path: ['precio_maximo'], message: 'El máximo debe ser igual o superior al mínimo.',
});
type Filtros = z.infer<typeof filtros>;
const inicial: Filtros = { busqueda: '', especie: '', precio_minimo: '', precio_maximo: '', disponible_minimo: '' };
const campos = [
  ['busqueda', 'Buscar por especie, embarcación o lote'], ['especie', 'Especie'],
  ['precio_minimo', 'Precio mínimo por kg (S/)'], ['precio_maximo', 'Precio máximo por kg (S/)'],
  ['disponible_minimo', 'Disponibilidad mínima (kg)'],
] as const;

export function Catalogo() {
  const { usuario } = useSesion();
  const navegar = useNavigate();
  const ubicacion = useLocation();
  const borrador = ubicacion.state as { borradorId?: string; pescadorId?: string | null } | null;
  const borradorId = borrador?.borradorId;
  const vendedor = borrador?.pescadorId;
  const [canasta, cambiarCanasta] = useState<Oferta[]>([]);
  const pescadorSeleccionado = vendedor ?? canasta[0]?.pescador_id;
  const [filtro, cambiarFiltro] = useState<Filtros>(inicial);
  const cargar = useCallback((p: number) => catalogo(p, filtro), [filtro]);
  const consulta = useListado(cargar);
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm<Filtros>({ resolver: zodResolver(filtros), defaultValues: inicial });
  return <div className="panel">
    <div className="panel-banner"><Fish className="panel-emblema" aria-hidden />
      <CabeceraPagina seccion="Pesca artesanal de Pucusana" titulo="Catálogo pesquero">
        Explora las capturas publicadas y su disponibilidad por kilogramo.
      </CabeceraPagina>
    </div>
    <Card><form className="filtros-gestion" noValidate onSubmit={handleSubmit((datos) => {
      cambiarFiltro(datos); consulta.cambiarPagina(1);
    })}>
      {campos.map(([id, etiqueta], i) => <Campo key={id} id={id} etiqueta={etiqueta} error={errors[id]?.message}>
        <Input type={i < 2 ? 'search' : 'text'} inputMode={i < 2 ? 'search' : 'decimal'}
          {...register(id)} {...atributosCampo(id, errors[id]?.message)} />
      </Campo>)}
      <Button type="submit">Filtrar</Button>
      <Button className="boton-contorno" onClick={() => { reset(inicial); cambiarFiltro(inicial); consulta.cambiarPagina(1); }}>Limpiar</Button>
    </form></Card>
    {usuario?.rol === 'RESTAURANTE' && <Card>
      <div className="acciones-gestion"><strong>Carrito · {canasta.length} {canasta.length === 1 ? 'lote' : 'lotes'}</strong>
        <Button disabled={!canasta.length} onClick={() => navegar('/app/restaurante/pedidos', {
          state: { lotes: canasta, borradorId },
        })}>{borradorId ? 'Agregar al borrador' : 'Preparar pedido'}</Button></div>
      <p>Selecciona lotes de un mismo pescador.</p>
      <Link className="boton boton-contorno form-gestion" to="/app/restaurante/suscripciones">Gestionar suscripciones por especie</Link>
    </Card>}
    <Listado consulta={consulta} vacio="No hay capturas publicadas con disponibilidad para esta búsqueda.">
      {({ items }) => <div className="ofertas-catalogo">{items.map((oferta) =>
        <article key={oferta.id} className="oferta-catalogo">
          <FotoEspecie key={oferta.especie} especie={oferta.especie} />
          <div className="oferta-cuerpo">
            <h2>{oferta.especie}</h2>
            <p><ShipWheel size={16} aria-hidden /> {oferta.embarcacion}</p>
            <div className="oferta-precio"><strong>{soles.format(Number(oferta.precio_kg))}</strong><span>por kg</span></div>
            <Badge tono="activo">{kg.format(Number(oferta.cantidad_disponible))} kg disponibles</Badge>
            {usuario?.rol === 'RESTAURANTE' && <Button className="boton-contorno"
              disabled={Boolean(pescadorSeleccionado && pescadorSeleccionado !== oferta.pescador_id)}
              aria-pressed={canasta.some((lote) => lote.id === oferta.id)} onClick={() => cambiarCanasta((actual) =>
                actual.some((lote) => lote.id === oferta.id) ? actual.filter((lote) => lote.id !== oferta.id) : [...actual, oferta],
              )}>{canasta.some((lote) => lote.id === oferta.id) ? 'Quitar del carrito' : 'Añadir al carrito'}</Button>}
          </div>
        </article>,
      )}</div>}
    </Listado>
  </div>;
}
