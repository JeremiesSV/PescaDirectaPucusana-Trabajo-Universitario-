import type { FieldValues, Path, UseFormSetError } from 'react-hook-form';
import { ErrorApi } from '../../lib/api/cliente';

export function mensaje(error: unknown): string {
  return error instanceof ErrorApi ? error.message : 'No se pudo completar la operación.';
}

export function mostrarCampos<T extends FieldValues>(
  error: unknown, campos: readonly Path<T>[], asignar: UseFormSetError<T>,
) {
  if (!(error instanceof ErrorApi)) return;
  for (const detalle of error.detalles) {
    const campo = campos.find((nombre) => nombre === detalle.campo);
    if (campo) asignar(campo, { message: detalle.mensaje });
  }
}
