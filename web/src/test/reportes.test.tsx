import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const json = (body: object) => new Response(JSON.stringify(body), { status: 200 });
afterEach(() => vi.unstubAllGlobals());

it('muestra compras propias, filtros y la trazabilidad con datos de la API', async () => {
  const envio = vi.fn(async (ruta: string) => {
    if (ruta.endsWith('/refresh')) return json({ access_token: 'test' });
    if (ruta.endsWith('/usuarios/yo')) return json({
      id: 'usuario', nombre: 'Restaurante', correo: 'r@example.org', rol: 'RESTAURANTE', activo: true,
      fecha_creacion: '2026-11-30T11:00:00Z',
    });
    if (ruta.includes('/trazabilidad/pedidos/')) return json({
      pedido: { id: 'pedido-prueba' }, historial: [{ estado: 'ENTREGADO', fecha: '2026-11-30T11:00:00Z' }],
      lotes: [{ origen: { id: 'lote', especie: 'Caballa', embarcacion: 'Lancha' }, movimientos: [], operaciones: [] }],
    });
    if (ruta.includes('/reportes/')) return json({ total: 1, pagina: 1, tamano: 20, indicadores: { registros: 1 },
      grupos: [{ grupo: 'ENTREGADO', cantidad: 1 }], items: [
        { id: 'pedido-prueba', estado: 'ENTREGADO', grupo: 'ENTREGADO', fecha: '2026-11-30T11:00:00Z', importe: '90.25' },
      ] });
    return json({ pendientes: 0 });
  });
  vi.stubGlobal('fetch', envio);
  render(<MemoryRouter initialEntries={['/app/restaurante/reportes']}><App /></MemoryRouter>);
  const usuario = userEvent.setup();
  expect(await screen.findByRole('heading', { name: 'Reportes y trazabilidad' })).toBeVisible();
  expect(screen.queryByRole('option', { name: 'Inventario' })).toBeNull();
  await usuario.selectOptions(screen.getByRole('combobox', { name: 'Reporte' }), 'ventas');
  await usuario.type(screen.getByLabelText('Fecha inicial'), '2026-01-01');
  await usuario.click(screen.getByRole('button', { name: 'Aplicar filtros' }));
  await usuario.click(await screen.findByRole('button', { name: 'Ver detalle' }));
  expect(await screen.findByRole('heading', { name: 'Caballa · Lancha' })).toBeVisible();
  expect(envio.mock.calls.some(([url]) => url.includes('desde=2026-01-01'))).toBe(true);
});
