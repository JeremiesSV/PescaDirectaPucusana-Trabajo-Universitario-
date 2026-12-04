import { render, screen, within } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { SeguimientoPedido } from '../components/ui/SeguimientoPedido';
import { consultarSeguimiento } from '../lib/api/logistica';

vi.mock('../lib/api/logistica', () => ({ consultarSeguimiento: vi.fn() }));
vi.mock('../components/ui/MapaRuta', () => ({
  MapaRuta: () => <p>Mapa base no disponible.</p>,
}));

beforeEach(() => vi.clearAllMocks());

it('mantiene un recorrido legible sin mapa externo', async () => {
  vi.mocked(consultarSeguimiento).mockResolvedValue({
    ruta: { distancia_km: '38', nodos: [
      { id: 'a', nombre: 'DPA', latitud: '-12', longitud: '-76', zona: 'Origen' },
      { id: 'b', nombre: 'Enlace', latitud: '-12', longitud: '-76', zona: 'Intermedia' },
      { id: 'c', nombre: 'Lima Sur', latitud: '-12', longitud: '-77', zona: 'Lima Sur' },
    ] },
    despacho: null,
    costo_flete: '41.25',
  });
  render(<SeguimientoPedido id="a" estado="EN_PREPARACION" visible />);
  expect(screen.getByRole('status')).toHaveTextContent('Consultando la ruta');
  const ruta = await screen.findByRole('list', { name: 'Paradas de la ruta' });
  expect(within(ruta).getAllByRole('listitem').map(x => x.textContent)).toEqual([
    'Origen · DPA', 'Enlace · Enlace', 'Destino de zona · Lima Sur',
  ]);
  expect(screen.getByText('38 km')).toBeInTheDocument();
  expect(await screen.findByText('Mapa base no disponible.')).toBeInTheDocument();
});

it('explica la ausencia de una ruta', async () => {
  vi.mocked(consultarSeguimiento).mockResolvedValue({ ruta: null, despacho: null, costo_flete: null });
  render(<SeguimientoPedido id="otra" estado="BORRADOR" visible />);
  expect(await screen.findByText('Esta zona aún no tiene un recorrido disponible.')).toBeInTheDocument();
});
