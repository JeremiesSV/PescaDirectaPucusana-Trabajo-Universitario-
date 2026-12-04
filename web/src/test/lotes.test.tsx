import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const usuario = { id: 'cuenta', nombre: 'Rosa', correo: 'rosa@example.org', rol: 'PESCADOR', activo: true };
const captura = {
  lote: { id: 'lote', desembarque_id: 'ciclo', especie_id: 'esp', precio_kg: '11.20', peso_inicial_kg: '5.125',
    estado: 'REGISTRADO', fecha_registro: '2026-11-30T10:00:00Z' },
  especie: 'Caballa', embarcacion: 'Pelícano', matricula: 'QA-1', fecha_desembarque: '2026-11-30T10:00:00Z',
  inventario: { cantidad_fisica: '5.125', cantidad_comprometida: '0', cantidad_disponible: '5.125' },
};
const json = (datos: object, status = 200) => new Response(JSON.stringify(datos), { status });
const pagina = (items: object[]) => json({ items, pagina: 1, tamano: 20, total: items.length });

function montar(ruta: string, atender: (ruta: string, init?: RequestInit) => Response) {
  const red = vi.fn<typeof fetch>((ruta, init) => {
    const url = String(ruta);
    if (url.endsWith('/refresh')) return Promise.resolve(json({ access_token: 'prueba' }));
    if (url.endsWith('/usuarios/yo')) return Promise.resolve(json(usuario));
    return Promise.resolve(atender(url, init));
  });
  vi.stubGlobal('fetch', red);
  render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
  return red;
}

afterEach(() => vi.unstubAllGlobals());

it('muestra ofertas reales del contrato y envía filtros de precio y disponibilidad', async () => {
  const red = montar('/app/pescador/catalogo', (ruta) => ruta.includes('precio_minimo=10.20')
    ? pagina([]) : pagina([{ id: 'lote', especie: 'Caballa', embarcacion: 'Pelícano',
      precio_kg: '11.20', cantidad_disponible: '5.125' }]));
  const teclado = userEvent.setup();
  expect(await screen.findByRole('heading', { name: 'Caballa' })).toBeVisible();
  await teclado.type(screen.getByLabelText('Precio mínimo por kg (S/)'), '10,20');
  await teclado.type(screen.getByLabelText('Disponibilidad mínima (kg)'), '3');
  await teclado.click(screen.getByRole('button', { name: 'Filtrar' }));
  expect(await screen.findByText('No hay capturas publicadas con disponibilidad para esta búsqueda.')).toBeVisible();
  expect(red.mock.calls.some(([url]) => String(url).includes('disponible_minimo=3'))).toBe(true);
});

it('registra una captura con su ciclo y muestra el inventario y la procedencia', async () => {
  let creada = false;
  const red = montar('/app/pescador/inventario', (ruta, init) => {
    if (ruta.includes('/embarcaciones')) return pagina([]);
    if (ruta.includes('/turnos-desembarque')) return pagina([{ id: 'ciclo', orden: 1, embarcacion: 'Pelícano', matricula: 'QA-1' }]);
    if (ruta.includes('/lotes/especies')) return pagina([{ id: 'esp', nombre: 'Caballa' }]);
    if (ruta.includes('/movimientos')) return pagina([{ id: 'ingreso', tipo: 'INGRESO', cantidad: '5.125', fecha: '2026-11-30T10:00:00Z' }]);
    if (init?.method === 'POST') { creada = true; return json(captura, 201); }
    return pagina(creada ? [captura] : []);
  });
  const teclado = userEvent.setup();
  await teclado.click(await screen.findByRole('button', { name: 'Registrar lote' }));
  await teclado.selectOptions(await screen.findByLabelText('Desembarque completado'), 'ciclo');
  await teclado.selectOptions(screen.getByLabelText('Especie de la captura'), 'esp');
  await teclado.type(screen.getByLabelText('Peso inicial (kg)'), '5,125');
  await teclado.type(screen.getByLabelText('Precio por kg (S/)'), '11.20');
  await teclado.click(screen.getByRole('button', { name: 'Guardar captura' }));
  await teclado.click(await screen.findByRole('button', { name: 'Ver captura' }));
  expect(await screen.findByRole('heading', { name: 'Caballa · Pelícano' })).toBeVisible();
  const tabla = await screen.findByRole('table', { name: 'Movimientos de inventario' });
  expect(within(tabla).getByText('Ingreso inicial')).toBeVisible();
  expect(red.mock.calls.some(([url, init]) => String(url).endsWith('/lotes') &&
    init?.body === JSON.stringify({ desembarque_id: 'ciclo', especie_id: 'esp', peso_inicial_kg: '5.125', precio_kg: '11.20' }))).toBe(true);
});
