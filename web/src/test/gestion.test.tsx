import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../App';
import type { Rol } from '../lib/api/tipos';

const cuenta = {
  id: 'persona', nombre: 'Rosa', correo: 'rosa@example.org', rol: 'PESCADOR',
  activo: true, telefono: null, fecha_creacion: '2026-11-30T10:00:00Z',
};
const admin = { ...cuenta, id: 'admin', nombre: 'Administradora', rol: 'ADMINISTRADOR' };
const barco = { id: 'barco', pescador_id: cuenta.id, nombre: 'Mar azul', matricula: 'PC-9', estado_operativo: 'Registrada' };
const pagina = (items: object[]) => ({ items, pagina: 1, tamano: 20, total: items.length });
const respuesta = (estado: number, cuerpo?: object) => new Response(cuerpo ? JSON.stringify(cuerpo) : null, { status: estado });

function abrir(ruta: string, rol: Rol, atender: (ruta: string, opciones?: RequestInit) => Response) {
  const persona = rol === 'ADMINISTRADOR' ? admin : { ...cuenta, rol };
  const peticion = vi.fn<typeof fetch>((url, opciones) => {
    const actual = String(url);
    if (actual.endsWith('/refresh')) return Promise.resolve(respuesta(200, { access_token: 'prueba' }));
    if (actual.endsWith('/usuarios/yo') && !opciones?.method) return Promise.resolve(respuesta(200, persona));
    return Promise.resolve(atender(actual, opciones));
  });
  vi.stubGlobal('fetch', peticion);
  render(<MemoryRouter initialEntries={[ruta]}><App /></MemoryRouter>);
  return peticion;
}

afterEach(() => vi.unstubAllGlobals());

it('actualiza el perfil y vuelve al ingreso tras cambiar la contraseña', async () => {
  const peticion = abrir('/app/pescador/perfil', 'PESCADOR', (ruta) =>
    ruta.endsWith('/contrasena') ? respuesta(204) : respuesta(200, { ...cuenta, nombre: 'Rosa Mar' }),
  );
  const usuario = userEvent.setup();
  const nombre = await screen.findByLabelText('Nombre', { exact: true });
  await usuario.clear(nombre);
  await usuario.type(nombre, 'Rosa Mar');
  await usuario.click(screen.getByRole('button', { name: 'Guardar perfil' }));
  expect(await screen.findByText('Rosa Mar')).toBeVisible();
  for (const etiqueta of ['Contraseña actual', 'Nueva contraseña', 'Confirma la nueva contraseña']) {
    await usuario.type(screen.getByLabelText(etiqueta, { exact: true }), 'Clave local 123');
  }
  await usuario.click(screen.getByRole('button', { name: 'Cambiar contraseña' }));
  expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeVisible();
  expect(peticion.mock.calls.some(([ruta, init]) => String(ruta).endsWith('/contrasena') && init?.method === 'PUT')).toBe(true);
});

it('filtra usuarios, protege las cuentas administrativas y permite gestionar el estado', async () => {
  const peticion = abrir('/app/administrador/usuarios', 'ADMINISTRADOR', (ruta, init) => {
    if (init?.method === 'PUT') return respuesta(200, { ...cuenta, activo: false });
    return respuesta(200, pagina(ruta.includes('busqueda=Rosa') ? [cuenta] : [cuenta, admin]));
  });
  const usuario = userEvent.setup();
  expect(await screen.findByText('Cuenta protegida')).toBeVisible();
  await usuario.type(screen.getByLabelText('Nombre o correo'), 'Rosa');
  await usuario.selectOptions(screen.getByLabelText('Filtrar por rol'), 'PESCADOR');
  await usuario.click(screen.getByRole('button', { name: 'Buscar' }));
  await usuario.click(await screen.findByRole('button', { name: 'Gestionar a Rosa' }));
  await usuario.selectOptions(screen.getByLabelText('Estado de la cuenta'), 'false');
  await usuario.click(screen.getByRole('button', { name: 'Guardar cambios' }));
  expect(await screen.findByText('Cuenta actualizada.')).toBeVisible();
  expect(peticion.mock.calls.some(([url]) => String(url).includes('rol=PESCADOR'))).toBe(true);
  expect(peticion.mock.calls.some(([url, init]) => String(url).endsWith('/usuarios/persona')
    && init?.body === JSON.stringify({ rol: 'PESCADOR', activo: false }))).toBe(true);
});

it('registra una embarcación y actualiza el listado del pescador', async () => {
  let guardada = false;
  abrir('/app/pescador/embarcaciones', 'PESCADOR', (_ruta, init) => {
    if (init?.method === 'POST') {
      guardada = true;
      return respuesta(201, barco);
    }
    return respuesta(200, pagina(guardada ? [barco] : []));
  });
  const usuario = userEvent.setup();
  expect(await screen.findByText('Aún no has registrado una embarcación.')).toBeVisible();
  await usuario.click(screen.getByRole('button', { name: 'Registrar embarcación' }));
  await usuario.type(screen.getByLabelText('Nombre de la embarcación'), barco.nombre);
  await usuario.type(screen.getByLabelText('Matrícula'), barco.matricula);
  await usuario.click(screen.getByRole('button', { name: 'Guardar embarcación' }));
  const tabla = await screen.findByRole('table', { name: 'Embarcaciones registradas' });
  expect(within(tabla).getByText('Registrada')).toBeVisible();
});

it('muestra la auditoría y deja la supervisión de embarcaciones en modo consulta', async () => {
  abrir('/app/administrador/auditoria', 'ADMINISTRADOR', (ruta) => respuesta(200, pagina(
    ruta.includes('/auditoria') ? [{
      id: 'registro', usuario_id: cuenta.id, entidad_id: barco.id, tipo_entidad: 'EMBARCACION',
      accion: 'EMBARCACION_REGISTRADA', descripcion: 'Registro de embarcación propia.',
      fecha: '2026-11-30T10:00:00Z',
    }] : [barco],
  )));
  const usuario = userEvent.setup();
  expect(await screen.findByText('Embarcación registrada')).toBeVisible();
  await usuario.click(screen.getByRole('link', { name: 'Embarcaciones' }));
  expect(await screen.findByText('Mar azul')).toBeVisible();
  expect(screen.queryByRole('button', { name: 'Registrar embarcación' })).toBeNull();
});
