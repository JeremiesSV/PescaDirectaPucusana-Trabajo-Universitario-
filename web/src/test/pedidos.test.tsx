import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const cuenta = { id: 'cuenta', nombre: 'Verificación', correo: 'qa@example.org', activo: true };
const json = (datos: object, status = 200) => new Response(JSON.stringify(datos), { status });
const pagina = (items: object[]) => json({ items, pagina: 1, tamano: 20, total: items.length });
const fecha = '2026-11-30T10:00:00Z';

function montar(ruta: string, rol: string, atender: (ruta: string, opciones?: RequestInit) => Response) {
  const red = vi.fn<typeof fetch>((ruta, init) => {
    const url = String(ruta);
    if (url.endsWith('/refresh')) return Promise.resolve(json({ access_token: 'prueba' }));
    if (url.endsWith('/usuarios/yo')) return Promise.resolve(json({ ...cuenta, rol }));
    return Promise.resolve(atender(url, init));
  });
  vi.stubGlobal('fetch', red);
  render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
  return red;
}
afterEach(() => vi.unstubAllGlobals());

it('agrupa lotes del mismo pescador y guarda el carrito personalizado en un borrador', async () => {
  const productos = [
    { id: 'uno', especie: 'Caballa', pescador_id: 'a' },
    { id: 'dos', especie: 'Jurel', pescador_id: 'a' },
    { id: 'tres', especie: 'Bonito', pescador_id: 'b' },
  ].map((p) => ({ ...p, embarcacion: 'Mar', precio_kg: '12.60', cantidad_disponible: '5' }));
  const red = montar('/app/restaurante/catalogo', 'RESTAURANTE', (ruta, init) => {
    if (ruta.includes('/catalogo?')) return pagina(productos);
    if (ruta.endsWith('/opciones')) return json({ zonas: ['Zona QA'], cortes: ['Entero'], empaques: ['Caja'], hielo: true });
    if (init?.method === 'POST') {
      const borrador = JSON.parse(String(init.body));
      return json({
        pedido: { id: 'pedido', estado: 'BORRADOR', fecha_creacion: fecha }, borrador, puede_deshacer: false,
        historial: [], resumen: { detalles: [], subtotal: '25.20', servicios: '0.00', costo_flete: '10.00', total: '35.20' },
      }, 201);
    }
    return pagina([]);
  });
  const teclado = userEvent.setup();
  const tarjeta = async (nombre: string) => within((await screen.findByRole('heading', { name: nombre })).closest('article')!);
  await teclado.click((await tarjeta('Caballa')).getByRole('button', { name: 'Añadir al carrito' }));
  expect((await tarjeta('Bonito')).getByRole('button', { name: 'Añadir al carrito' })).toBeDisabled();
  await teclado.click((await tarjeta('Jurel')).getByRole('button', { name: 'Añadir al carrito' }));
  await teclado.click(screen.getByRole('button', { name: 'Preparar pedido' }));
  await teclado.type(await screen.findByLabelText('Dirección o punto de entrega'), 'Dirección QA');
  await teclado.selectOptions(screen.getByLabelText('Zona de flete'), 'Zona QA');
  await teclado.click(screen.getByRole('button', { name: 'Guardar borrador' }));
  expect(await screen.findByRole('heading', { name: 'Resumen comercial' })).toBeVisible();
  const llamada = red.mock.calls.find(([ruta, init]) => String(ruta).endsWith('/pedidos') && init?.method === 'POST');
  expect(JSON.parse(String(llamada?.[1]?.body)).detalles.map((d: { lote_id: string }) => d.lote_id)).toEqual(['uno', 'dos']);
  expect(screen.getByRole('button', { name: 'Enviar pedido' })).toBeEnabled();
});

it('permite al pescador aceptar un pedido pendiente y visualizar su historial', async () => {
  const pendiente = { id: 'pedido', estado: 'PENDIENTE', fecha_creacion: fecha, costo_flete: '10.00' };
  const red = montar('/app/pescador/pedidos', 'PESCADOR', (ruta, init) =>
    ruta.includes('/pedidos?') ? pagina([pendiente]) : json({
      pedido: { ...pendiente, estado: init?.method === 'PUT' ? 'CONFIRMADO' : 'PENDIENTE' },
      borrador: { destino: 'Dirección QA', zona: 'Zona QA', detalles: [] },
      historial: [{ id: 'h', estado: 'PENDIENTE', fecha }], puede_deshacer: false,
      resumen: { detalles: [], subtotal: '25', servicios: '0', costo_flete: '10', total: '35' },
    }));
  const teclado = userEvent.setup();
  await teclado.click(await screen.findByRole('button', { name: 'Ver pedido' }));
  await teclado.click(screen.getByRole('button', { name: 'Aceptar pedido' }));
  await teclado.click(screen.getByRole('button', { name: 'Confirmar acción' }));
  expect(await screen.findByRole('button', { name: 'Iniciar preparación' })).toBeVisible();
  expect(red.mock.calls.some(([url, init]) => String(url).endsWith('/pedido/estado') &&
    init?.body === JSON.stringify({ estado: 'CONFIRMADO' }))).toBe(true);
});
