import { fireEvent, render } from '@testing-library/react';
import { expect, it } from 'vitest';
import { FotoEspecie } from '../components/ui/FotoEspecie';

it.each([
  ['Caballa · Demostración abc123', 'caballa'],
  ['Bonito · Demostración otro-id', 'bonito'],
  ['Sarda chiliensis', 'bonito'],
])('reconoce la especie de la tarjeta %s', (especie, archivo) => {
  const { container } = render(<FotoEspecie especie={especie} />);
  expect(container.querySelector('img')).toHaveAttribute('src', '/images/' + archivo + '.jpg');
});

it('conserva el icono cuando no hay fotografía o la imagen falla', () => {
  const conocida = render(<FotoEspecie especie="Caballa" />);
  fireEvent.error(conocida.container.querySelector('img')!);
  expect(conocida.container.querySelector('svg')).toBeInTheDocument();
  const desconocida = render(<FotoEspecie especie="Jurel" />);
  expect(desconocida.container.querySelector('svg')).toBeInTheDocument();
});
