import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import { PagoPedido } from '../features/gestion/PagoPedido';
import { confirmarPago, consultarPago, registrarPago } from '../lib/api/pagos';
import type { VistaPago } from '../lib/api/pagos';

vi.mock('../lib/api/pagos', () => ({
  consultarPago: vi.fn(), registrarPago: vi.fn(), confirmarPago: vi.fn(),
}));
const pendiente: VistaPago = {
  importe: '90.25', estado: 'PENDIENTE', metodo: null, registrado_en: null, confirmado_en: null,
};
const declarado: VistaPago = { ...pendiente, metodo: 'YAPE', estado: 'POR_CONFIRMAR' };

beforeEach(() => vi.resetAllMocks());

it('declara solo el método desde el detalle del restaurante', async () => {
  vi.mocked(consultarPago).mockResolvedValue(pendiente);
  vi.mocked(registrarPago).mockResolvedValue({ ...declarado, metodo: 'PLIN' });
  render(<PagoPedido id="pedido" rol="RESTAURANTE" />);
  const usuario = userEvent.setup();
  expect(await screen.findByText('Pendiente')).toBeVisible();
  expect(screen.getByText(/90\.25/)).toBeVisible();
  await usuario.selectOptions(screen.getByLabelText('Método de pago'), 'PLIN');
  await usuario.click(screen.getByRole('button', { name: 'Declarar pago' }));
  expect(registrarPago).toHaveBeenCalledWith('pedido', 'PLIN');
  expect(await screen.findByText('Por confirmar')).toBeVisible();
});

it('muestra confirmación únicamente al pescador', async () => {
  vi.mocked(consultarPago).mockResolvedValue(declarado);
  vi.mocked(confirmarPago).mockResolvedValue({ ...declarado, estado: 'CONFIRMADO' });
  const vista = render(<PagoPedido id="pedido" rol="ADMINISTRADOR" />);
  expect(await screen.findByText('Por confirmar')).toBeVisible();
  expect(screen.queryByRole('button', { name: 'He recibido el pago' })).toBeNull();
  vista.rerender(<PagoPedido id="pedido" rol="PESCADOR" />);
  const usuario = userEvent.setup();
  await usuario.click(screen.getByRole('button', { name: 'He recibido el pago' }));
  await usuario.click(screen.getByRole('button', { name: 'Confirmar recepción' }));
  expect(confirmarPago).toHaveBeenCalledWith('pedido');
  expect(await screen.findByText('Confirmado')).toBeVisible();
});
