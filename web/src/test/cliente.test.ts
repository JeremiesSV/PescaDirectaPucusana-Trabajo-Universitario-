import { afterEach, describe, expect, it, vi } from 'vitest';

const respuesta = (estado: number, cuerpo: object = {}) =>
  new Response(estado === 204 ? null : JSON.stringify(cuerpo), { status: estado });

afterEach(() => { vi.unstubAllGlobals(); vi.resetModules(); });

describe('Cliente HTTP', () => {
  it('envía credenciales del mismo origen y el Bearer al consultar el perfil tras iniciar sesión', async () => {
    const envio = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(respuesta(200, { access_token: 'token-de-prueba' }))
      .mockResolvedValueOnce(respuesta(200, { ok: true }));
    vi.stubGlobal('fetch', envio);
    const { autenticar, protegido } = await import('../lib/api/cliente');

    await autenticar({});
    await expect(protegido('/usuarios/yo')).resolves.toEqual({ ok: true });

    expect(envio).toHaveBeenNthCalledWith(1, '/api/v1/auth/login', expect.objectContaining({
      credentials: 'include',
    }));
    expect(envio).toHaveBeenNthCalledWith(2, '/api/v1/usuarios/yo', expect.objectContaining({
      credentials: 'same-origin',
    }));
    expect(new Headers(envio.mock.calls[1][1]?.headers).get('Authorization')).toBe('Bearer token-de-prueba');
  });

  it('comparte una renovación y reintenta cada solicitud una sola vez', async () => {
    let resolver!: (r: Response) => void;
    const pendiente = new Promise<Response>((resolve) => { resolver = resolve; });
    const envio = vi.fn<typeof fetch>((ruta, opciones) => {
      const url = String(ruta);
      const headers = new Headers(opciones?.headers);
      if (url.endsWith('/refresh')) {
        expect(opciones?.credentials).toBe('include');
        return pendiente;
      }
      expect(opciones?.credentials).toBe('same-origin');
      return Promise.resolve(headers.has('Authorization') ? respuesta(200, { ok: true }) : respuesta(401));
    });
    vi.stubGlobal('fetch', envio);
    const { protegido } = await import('../lib/api/cliente');
    const primera = protegido('/usuarios/yo');
    const segunda = protegido('/administracion/resumen-usuarios');
    await vi.waitFor(() => expect(envio.mock.calls.filter(([ruta]) => String(ruta).endsWith('/refresh'))).toHaveLength(1));
    resolver(respuesta(200, { access_token: 'token-de-prueba' }));
    await expect(Promise.all([primera, segunda])).resolves.toEqual([{ ok: true }, { ok: true }]);
    expect(envio).toHaveBeenCalledTimes(5);
  });

  it('notifica la pérdida de sesión sin renovar otra vez si el reintento devuelve 401', async () => {
    const envio = vi.fn<typeof fetch>((ruta) => Promise.resolve(
      String(ruta).endsWith('/refresh') ? respuesta(200, { access_token: 'token-de-prueba' }) : respuesta(401),
    ));
    vi.stubGlobal('fetch', envio);
    const { protegido, alPerderSesion } = await import('../lib/api/cliente');
    const perdida = vi.fn();
    alPerderSesion(perdida);
    await expect(protegido('/usuarios/yo')).rejects.toMatchObject({ estado: 401 });
    expect(perdida).toHaveBeenCalledOnce();
    expect(envio).toHaveBeenCalledTimes(3);
  });

  it('mantiene la sesión si falla el cierre y la descarta al confirmarlo', async () => {
    const envio = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(respuesta(200, { access_token: 'token-de-prueba' }))
      .mockResolvedValueOnce(respuesta(503))
      .mockResolvedValueOnce(respuesta(204));
    vi.stubGlobal('fetch', envio);
    const { autenticar, terminarSesion, alPerderSesion } = await import('../lib/api/cliente');
    const perdida = vi.fn();
    alPerderSesion(perdida);
    await autenticar({});
    await expect(terminarSesion()).rejects.toMatchObject({ estado: 503 });
    expect(perdida).not.toHaveBeenCalled();
    await expect(terminarSesion()).resolves.toBeUndefined();
    expect(perdida).toHaveBeenCalledOnce();
  });
});
