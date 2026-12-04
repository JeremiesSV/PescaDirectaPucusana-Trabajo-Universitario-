import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const usuario = { id: 'admin', nombre: 'María', correo: 'admin@example.org', rol: 'ADMINISTRADOR', activo: true };
const respuesta = (datos: object, status = 200) => new Response(JSON.stringify(datos), { status });
const pagina = (items: object[]) => respuesta({ items, pagina: 1, tamano: 20, total: items.length });

function montar(ruta: string, responder: (url: string, init?: RequestInit) => Response) {
  const red = vi.fn<typeof fetch>((ruta, init) => {
    const url = String(ruta);
    if (url.endsWith('/refresh')) return Promise.resolve(respuesta({ access_token: 'prueba' }));
    if (url.endsWith('/usuarios/yo')) return Promise.resolve(respuesta(usuario));
    return Promise.resolve(responder(url, init));
  });
  vi.stubGlobal('fetch', red);
  render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
  return red;
}

afterEach(() => vi.unstubAllGlobals());

it('muestra el orden y permite autorizar el atraque únicamente al frente', async () => {
  const turno = { id: 'uno', posicion: 1, orden: 8, estado: 'EN_ESPERA', embarcacion: 'Pelícano',
    matricula: 'P1', fecha_solicitud: '2026-11-30T12:00:00Z' };
  const red = montar('/app/administrador/desembarque', (_url, init) => init?.method === 'PUT'
    ? respuesta({ ...turno, estado: 'ATRACADA' })
    : pagina([turno, { ...turno, id: 'dos', posicion: 2, embarcacion: 'Gaviota' }]));
  const teclado = userEvent.setup();
  expect(await screen.findByRole('table', { name: 'Turnos de desembarque' })).toBeVisible();
  const segunda = screen.getByRole('row', { name: /Gaviota/ });
  expect(within(segunda).getByRole('cell', { name: '2' })).toBeVisible();
  expect(within(segunda).queryByRole('button', { name: 'Autorizar atraque' })).toBeNull();
  await teclado.click(screen.getByRole('button', { name: 'Autorizar atraque' }));
  expect(await screen.findByRole('heading', { name: 'Seguimiento de Pelícano' })).toBeVisible();
  expect(screen.getByText('Atracada', { exact: true })).toHaveAttribute('aria-current', 'step');
  expect(red.mock.calls.some(([url, init]) => String(url).endsWith('/uno/estado') && init?.method === 'PUT')).toBe(true);
});

it('consulta restricciones y valida el periodo antes del envío', async () => {
  const datos = { id: 'especie', nombre: 'Caballa', categoria: 'Pelágicos', activa: true };
  const red = montar('/app/administrador/especies', (url) => url.includes('/restricciones')
    ? pagina([{ id: 'periodo', fecha_inicio: '2026-11-28', fecha_fin: '2026-11-30', motivo: 'Registro de prueba', vigente: true }])
    : pagina([datos]));
  const teclado = userEvent.setup();
  await teclado.click(await screen.findByRole('button', { name: 'Ver restricciones' }));
  expect(await screen.findByText('Vigente en el registro')).toBeVisible();
  await teclado.click(screen.getByRole('button', { name: 'Registrar restricción' }));
  const { fireEvent } = await import('@testing-library/react');
  fireEvent.change(screen.getByLabelText('Fecha de inicio'), { target: { value: '2026-12-02' } });
  fireEvent.change(screen.getByLabelText('Fecha de fin'), { target: { value: '2026-12-01' } });
  await teclado.type(screen.getByLabelText('Motivo'), 'Clave de prueba');
  await teclado.click(screen.getByRole('button', { name: 'Guardar restricción' }));
  expect(await screen.findByText('La fecha de fin debe ser igual o posterior al inicio.')).toBeVisible();
  expect(red.mock.calls.some(([url, init]) => String(url).endsWith('/restricciones') && init?.method === 'POST')).toBe(false);
});
