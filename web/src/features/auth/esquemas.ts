import { z } from 'zod';

export const requisitosClave = [
  { texto: 'Entre 10 y 128 caracteres', cumple: (clave: string) => {
    const longitud = Array.from(clave).length;
    return longitud >= 10 && longitud <= 128;
  } },
  { texto: 'Al menos una letra', cumple: (clave: string) => /\p{L}/u.test(clave) },
  { texto: 'Al menos un dígito', cumple: (clave: string) => /[\p{Nd}\p{No}]/u.test(clave) },
];

const correo = z.string().trim().email('Ingresa un correo válido.').max(254, 'Usa hasta 254 caracteres.');
export const esquemaIngreso = z.object({
  correo,
  contrasena: z.string().min(1, 'Ingresa tu contraseña.').refine(
    (clave) => Array.from(clave).length <= 128, 'Usa hasta 128 caracteres.',
  ),
});
export const esquemaRegistro = z.object({
  nombre: z.string().trim().min(1, 'Ingresa tu nombre.').max(120, 'Usa hasta 120 caracteres.'),
  correo,
  rol: z.enum(['PESCADOR', 'RESTAURANTE'], { message: 'Selecciona un tipo de cuenta.' }),
  telefono: z.string().trim().max(20, 'Usa hasta 20 caracteres.'),
  contrasena: z.string().refine(
    (clave) => requisitosClave.every(({ cumple }) => cumple(clave)),
    'Completa los requisitos de la contraseña.',
  ),
});
export type DatosRegistro = z.infer<typeof esquemaRegistro>;
