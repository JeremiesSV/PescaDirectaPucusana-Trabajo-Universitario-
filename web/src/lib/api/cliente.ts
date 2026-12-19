const raiz = '/api/v1';
const auth = '/auth/';
export class ErrorApi extends Error {
  constructor(
    public readonly estado: number,
    mensaje: string,
    public readonly detalles: { campo: string; mensaje: string }[] = [],
  ) { super(mensaje); }
}

let acceso: string | null = null;
let renovacion: Promise<void> | null = null;
let version = 0;
let cerrando = false;
const oyentes = new Set<() => void>();

export function alPerderSesion(oyente: () => void) {
  oyentes.add(oyente);
  return () => { oyentes.delete(oyente); };
}

export function descartarSesion() {
  acceso = null;
  version++;
  oyentes.forEach((oyente) => oyente());
}

function conBloqueo<T>(operar: () => Promise<T>): Promise<T> {
  // Coordina la cookie compartida entre pestañas del mismo origen cuando el navegador lo admite.
  return typeof navigator !== 'undefined' && navigator.locks
    ? navigator.locks.request('pdp-sesion', operar)
    : operar();
}

async function enviar<T>(ruta: string, opciones: RequestInit = {}, token = acceso): Promise<T> {
  const headers = new Headers(opciones.headers);
  if (opciones.body) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', 'Bearer ' + token);
  let respuesta: Response;
  try {
    respuesta = await fetch(ruta.startsWith('/api/notificaciones/v1/') ? ruta : raiz + ruta, {
      ...opciones, headers, cache: 'no-store',
      // El túnel privado necesita su cookie en las solicitudes al mismo origen.
      credentials: ruta.startsWith(auth) ? 'include' : 'same-origin',
      signal: opciones.signal ?? AbortSignal.timeout(12000),
    });
  } catch {
    throw new ErrorApi(0, 'No se pudo conectar. Comprueba tu conexión e inténtalo de nuevo.');
  }
  if (!respuesta.ok) {
    const error = await respuesta.json().catch(() => null);
    throw new ErrorApi(
      respuesta.status,
      respuesta.status >= 500 ? 'El servicio no está disponible en este momento.'
        : error?.mensaje ?? 'No se pudo completar la solicitud.',
      Array.isArray(error?.detalles) ? error.detalles : [],
    );
  }
  return (respuesta.status === 204 ? undefined : await respuesta.json()) as T;
}

type Acceso = { access_token: string };
const post = (datos?: object): RequestInit => ({
  method: 'POST', body: datos === undefined ? undefined : JSON.stringify(datos),
});

export function renovar() {
  if (cerrando) return Promise.reject(new ErrorApi(401, 'La sesión está cerrada.'));
  if (!renovacion) {
    const generacion = version;
    renovacion = conBloqueo(async () => {
      if (cerrando || generacion !== version) return;
      const resultado = await enviar<Acceso>(auth + 'refresh', post(), null);
      if (generacion === version) acceso = resultado.access_token;
    }).catch((error: unknown) => {
      if (generacion === version) descartarSesion();
      throw error;
    }).finally(() => { renovacion = null; });
  }
  return renovacion;
}

export async function protegido<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const inicial = acceso;
  const generacion = version;
  try { return await enviar<T>(ruta, opciones, inicial); }
  catch (error) {
    if (!(error instanceof ErrorApi) || error.estado !== 401 || cerrando || generacion !== version) throw error;
    if (!acceso || inicial === acceso) await renovar();
    if (!acceso || generacion !== version) throw error;
    try { return await enviar<T>(ruta, opciones); }
    catch (fallo) {
      if (fallo instanceof ErrorApi && fallo.estado === 401 && generacion === version) descartarSesion();
      throw fallo;
    }
  }
}

export const registrarCuenta = <T>(datos: object) => enviar<T>(auth + 'registro', post(datos), null);

export async function autenticar(datos: object) {
  await conBloqueo(async () => {
    const resultado = await enviar<Acceso>(auth + 'login', post(datos), null);
    version++;
    acceso = resultado.access_token;
  });
}

export async function terminarSesion() {
  cerrando = true;
  try {
    await renovacion?.catch(() => undefined);
    await conBloqueo(() => enviar<void>(auth + 'logout', post()));
    descartarSesion();
  } finally { cerrando = false; }
}
