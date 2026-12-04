import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { alPerderSesion, ErrorApi, renovar, terminarSesion } from '../../lib/api/cliente';
import { iniciarSesion, miCuenta } from '../../lib/api/cuentas';
import type { Credenciales, Usuario } from '../../lib/api/tipos';

type Estado = 'cargando' | 'anonima' | 'autenticada' | 'error';
type Contexto = {
  estado: Estado;
  usuario: Usuario | null;
  restaurar: () => Promise<void>;
  entrar: (datos: Credenciales) => Promise<Usuario>;
  salir: () => Promise<void>;
  actualizarCuenta: (usuario: Usuario) => void;
};
const Sesion = createContext<Contexto | null>(null);

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [estado, cambiarEstado] = useState<Estado>('cargando');
  const [usuario, cambiarUsuario] = useState<Usuario | null>(null);
  const operacion = useRef(0);
  const restaurar = useCallback(async () => {
    const actual = ++operacion.current;
    cambiarEstado('cargando');
    try {
      await renovar();
      const cuenta = await miCuenta();
      if (actual !== operacion.current) return;
      cambiarUsuario(cuenta);
      cambiarEstado('autenticada');
    } catch (error) {
      if (actual !== operacion.current) return;
      cambiarUsuario(null);
      cambiarEstado(error instanceof ErrorApi && [401, 403].includes(error.estado) ? 'anonima' : 'error');
    }
  }, []);

  useEffect(() => {
    const quitar = alPerderSesion(() => {
      cambiarUsuario(null);
      cambiarEstado('anonima');
    });
    void restaurar();
    return () => { operacion.current++; quitar(); };
  }, [restaurar]);

  async function entrar(datos: Credenciales) {
    operacion.current++;
    const cuenta = await iniciarSesion(datos);
    cambiarUsuario(cuenta);
    cambiarEstado('autenticada');
    return cuenta;
  }

  return <Sesion.Provider value={{ estado, usuario, restaurar, entrar, salir: terminarSesion, actualizarCuenta: cambiarUsuario }}>
    {children}
  </Sesion.Provider>;
}

export function useSesion() {
  const valor = useContext(Sesion);
  if (!valor) throw new Error('El proveedor de sesión es obligatorio.');
  return valor;
}
