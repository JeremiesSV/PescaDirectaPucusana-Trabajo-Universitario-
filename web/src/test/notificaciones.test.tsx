import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const prefijo = '/api/notificaciones/v1';
const cuenta = { id: 'rest', nombre: 'Restaurante', correo: 'rest@example.org', rol: 'RESTAURANTE', activo: true };
const json = (datos: object, status = 200) => new Response(JSON.stringify(datos), { status });
const pagina = (items: object[]) => json({ items, total: items.length, pagina: 1, tamano: 20 });

function abrir(ruta: string, responder: (ruta: string, init?: RequestInit) => Response) {
  const red = vi.fn<typeof fetch>((url, init) => {
    const ruta = String(url);
    if (ruta.endsWith('/refresh')) return Promise.resolve(json({ access_token: 'prueba' }));
    if (ruta.endsWith('/usuarios/yo')) return Promise.resolve(json(cuenta));
    return Promise.resolve(responder(ruta, init));
  });
  vi.stubGlobal('fetch', red);
  render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
  return red;
}

afterEach(() => vi.unstubAllGlobals());

it('lee una notificación propia y refresca el contador en la campana', async () => {
  let leida = false;
  const red = abrir('/app/restaurante/notificaciones', (ruta, init) => {
    if (ruta.endsWith('/contador')) return json({ pendientes: leida ? 0 : 1 });
    if (init?.method === 'PUT') { leida = true; return new Response(null, { status: 204 }); }
    return pagina([{ id: 'aviso', titulo: 'Nueva oferta pesquera', mensaje: 'Disponible en el catálogo.',
      leida, fecha: '2026-11-30T14:00:00Z' }]);
  });
  const teclado = userEvent.setup();
  await pantallaCargada();
  await waitFor(() => expect(screen.getByRole('link', { name: 'Notificaciones, 1 sin leer' })).toBeVisible(), { timeout: 2000 });
  await teclado.click(screen.getByRole('button', { name: 'Marcar como leída' }));
  expect(await screen.findByText('Leída', { exact: true })).toBeVisible();
  expect(await screen.findByRole('link', { name: /^Notificaciones$/ })).toBeVisible();
  const lectura = red.mock.calls.find(([ruta]) => ruta === prefijo + '/notificaciones/aviso/lectura');
  expect(lectura?.[1]?.credentials).toBe('same-origin');
  expect(new Headers(lectura?.[1]?.headers).get('Authorization')).toBe('Bearer prueba');
});

async function pantallaCargada() {
  expect(await screen.findByRole('heading', { name: 'Nueva oferta pesquera' })).toBeVisible();
}

it('suscribe y cancela desde el catálogo con estado actualizado', async () => {
  let activa = false;
  abrir('/app/restaurante/catalogo', (ruta, init) => {
    if (ruta.endsWith('/contador')) return json({ pendientes: 0 });
    if (init?.method === 'PUT' || init?.method === 'DELETE') {
      activa = init.method === 'PUT'; return new Response(null, { status: 204 });
    }
    if (ruta.includes('/suscripciones?')) return pagina(activa
      ? [{ id: 's', especie_id: 'e', especie_nombre: 'Caballa', activa }] : []);
    if (ruta.includes('/especies?')) return pagina([{ id: 'e', nombre: 'Caballa', categoria: 'Mar', suscrita: activa }]);
    return pagina([]);
  });
  const teclado = userEvent.setup();
  await teclado.click(await screen.findByRole('link', { name: 'Gestionar suscripciones por especie' }));
  await teclado.click(await screen.findByRole('button', { name: 'Suscribirme' }));
  expect(await screen.findByText('Suscrita')).toBeVisible();
  await teclado.click(screen.getByRole('button', { name: 'Mis suscripciones' }));
  await teclado.click(await screen.findByRole('button', { name: 'Cancelar suscripción' }));
  expect(await screen.findByText('Aún no tienes suscripciones activas.')).toBeVisible();
});
