import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';

const cuenta = {
  id: 'prueba', nombre: 'Rosa', correo: 'rosa@example.org', rol: 'PESCADOR',
  activo: true, telefono: null, fecha_creacion: '2026-11-30T10:00:00Z',
};
const respuesta = (estado: number, datos?: object) =>
  new Response(datos ? JSON.stringify(datos) : null, { status: estado });

function abrir(ruta: string, envio: typeof fetch) {
  vi.stubGlobal('fetch', envio);
  return render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
}

afterEach(() => vi.unstubAllGlobals());

it('redirige al login cuando falta una sesión', async () => {
  abrir('/app/pescador', vi.fn().mockResolvedValue(respuesta(401)));
  expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeVisible();
});

it('deniega un panel ajeno después de restaurar la identidad desde la API', async () => {
  abrir('/app/administrador', vi.fn()
    .mockResolvedValueOnce(respuesta(200, { access_token: 'prueba' }))
    .mockResolvedValueOnce(respuesta(200, cuenta)));
  expect(await screen.findByRole('heading', { name: 'Acceso denegado' })).toBeVisible();
});

it('valida el formulario y registra sin iniciar sesión automáticamente', async () => {
  const envio = vi.fn()
    .mockResolvedValueOnce(respuesta(401))
    .mockResolvedValueOnce(respuesta(201, cuenta));
  abrir('/registro', envio);
  const usuario = userEvent.setup();
  await screen.findByRole('heading', { name: 'Crea tu cuenta' });
  await usuario.click(screen.getByRole('button', { name: 'Crear cuenta' }));
  expect(await screen.findByText('Ingresa tu nombre.')).toBeVisible();
  expect(envio).toHaveBeenCalledTimes(1);
  await usuario.type(screen.getByLabelText('Nombre', { exact: true }), 'Rosa');
  await usuario.type(screen.getByLabelText('Correo electrónico'), 'rosa@example.org');
  await usuario.type(screen.getByLabelText('Contraseña', { exact: true }), 'PruebaLocal21');
  await usuario.click(screen.getByRole('button', { name: 'Mostrar contraseña' }));
  expect(screen.getByLabelText('Contraseña', { exact: true })).toHaveAttribute('type', 'text');
  await usuario.click(screen.getByRole('button', { name: 'Crear cuenta' }));
  expect(await screen.findByText('Cuenta creada. Ya puedes iniciar sesión.')).toBeVisible();
  expect(envio).toHaveBeenCalledTimes(2);
  expect(envio.mock.calls[1][0]).toBe('/api/v1/auth/registro');
});

it('pide confirmación, permite cancelar con Escape y confirma el cierre', async () => {
  const envio = vi.fn(async (entrada: RequestInfo | URL) => {
    const ruta = String(entrada);
    if (ruta.endsWith('/refresh')) return respuesta(200, { access_token: 'prueba' });
    if (ruta.endsWith('/usuarios/yo')) return respuesta(200, cuenta);
    if (ruta.endsWith('/logout')) return respuesta(204);
    return respuesta(200, { items: [], indicadores: { importe: 0 }, grupos: [], total: 0 });
  });
  abrir('/app/pescador', envio);
  const usuario = userEvent.setup();
  await screen.findByRole('heading', { name: 'Panel del pescador' });
  await usuario.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
  expect(screen.getByRole('dialog', { name: '¿Cerrar sesión?' })).toBeVisible();
  await usuario.keyboard('{Escape}');
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(screen.getByRole('button', { name: 'Cerrar sesión' })).toHaveFocus();
  expect(envio.mock.calls.some(([ruta]) => String(ruta).endsWith('/logout'))).toBe(false);
  await usuario.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
  await usuario.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cerrar sesión' }));
  expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeVisible();
  expect(envio).toHaveBeenCalledWith('/api/v1/auth/logout', expect.any(Object));
});

it('muestra los conteos que devuelve el resumen administrativo', async () => {
  abrir('/app/administrador', vi.fn(async (entrada: RequestInfo | URL) => {
    const ruta = String(entrada);
    if (ruta.endsWith('/refresh')) return respuesta(200, { access_token: 'prueba' });
    if (ruta.endsWith('/usuarios/yo')) return respuesta(200, { ...cuenta, rol: 'ADMINISTRADOR' });
    if (ruta.includes('/resumen')) return respuesta(200, {
      total: 7, activos: 5, inactivos: 2, por_rol: { PESCADOR: 1, RESTAURANTE: 4, ADMINISTRADOR: 2 },
    });
    return respuesta(200, { items: [], indicadores: { importe: 0, disponible_kg: 0 }, grupos: [], total: 0 });
  }));
  const titulo = await screen.findByRole('heading', { name: 'Cuentas totales' });
  expect(titulo.parentElement).toHaveTextContent('7');
});
