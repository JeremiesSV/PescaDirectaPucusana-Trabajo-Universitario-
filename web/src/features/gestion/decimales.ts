import { z } from 'zod';

export function decimalPositivo(enteros: number, decimales: number) {
  const patron = new RegExp('^\\d{1,' + enteros + '}(?:[.,]\\d{1,' + decimales + '})?$');
  return z.string().trim().refine(
    (valor) => patron.test(valor) && /[1-9]/.test(valor),
    'Ingresa un valor positivo con hasta ' + decimales + ' decimales.',
  ).transform((valor) => valor.replace(',', '.'));
}

export const kg = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 3 });
export const soles = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });
