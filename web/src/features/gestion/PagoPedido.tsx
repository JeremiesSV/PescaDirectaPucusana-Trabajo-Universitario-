import { zodResolver } from '@hookform/resolvers/zod';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Campo } from '../../components/ui/Campo';
import { Card } from '../../components/ui/Card';
import { EstadoError } from '../../components/ui/EstadoError';
import { Select } from '../../components/ui/Select';
import { Skeleton } from '../../components/ui/Skeleton';
import { confirmarPago, consultarPago, registrarPago } from '../../lib/api/pagos';
import type { EstadoPago, MetodoPago, VistaPago } from '../../lib/api/pagos';
import type { Rol } from '../../lib/api/tipos';
import { soles } from './decimales';
import { mensaje } from './formularios';

const metodos: Record<MetodoPago, string> = {
  YAPE: 'Yape', PLIN: 'Plin', TRANSFERENCIA_BANCARIA: 'Transferencia bancaria',
  EFECTIVO_CONTRA_ENTREGA: 'Efectivo contra entrega',
};
const estados: Record<EstadoPago, string> = {
  PENDIENTE: 'Pendiente', POR_CONFIRMAR: 'Por confirmar', CONFIRMADO: 'Confirmado',
};
const esquema = z.object({
  metodo: z.enum(['YAPE', 'PLIN', 'TRANSFERENCIA_BANCARIA', 'EFECTIVO_CONTRA_ENTREGA']),
});

export function PagoPedido({ id, rol }: { id: string; rol: Rol }) {
  const [pago, actualizar] = useState<VistaPago>();
  const [error, cambiarError] = useState('');
  const [intento, reintentar] = useState(0);
  const [ocupado, cambiarOcupado] = useState(false);
  const [confirmacion, cambiarConfirmacion] = useState(false);
  const { register, handleSubmit } = useForm<z.infer<typeof esquema>>({
    resolver: zodResolver(esquema), defaultValues: { metodo: 'YAPE' },
  });

  useEffect(() => {
    let activo = true;
    consultarPago(id).then(
      dato => { if (activo) actualizar(dato); },
      fallo => { if (activo) cambiarError(mensaje(fallo)); },
    );
    return () => { activo = false; };
  }, [id, intento]);

  async function operar(accion: () => Promise<VistaPago>) {
    cambiarOcupado(true);
    cambiarError('');
    try {
      actualizar(await accion());
      cambiarConfirmacion(false);
    } catch (fallo) {
      cambiarError(mensaje(fallo));
      reintentar(v => v + 1);
    } finally {
      cambiarOcupado(false);
    }
  }

  const [entero, centimos = '00'] = pago?.importe.split('.') ?? ['0'];
  const importe = soles.formatToParts(BigInt(entero))
    .map(p => p.type === 'fraction' ? centimos.padEnd(2, '0') : p.value).join('');

  return <Card>
    <h2>Pago del pedido</h2>
    {error && <EstadoError mensaje={error} reintentar={() => { cambiarError(''); reintentar(v => v + 1); }} />}
    {!pago ? !error && <Skeleton mensaje="Consultando el pago…" /> : <>
      <p>Importe acordado <strong>{importe}</strong></p>
      <p>Estado <Badge tono={pago.estado === 'CONFIRMADO' ? 'activo' : 'neutro'}>{estados[pago.estado]}</Badge></p>
      {pago.metodo && <p>Método declarado {metodos[pago.metodo]}</p>}
      {rol === 'RESTAURANTE' && pago.estado === 'PENDIENTE' &&
        <form className="form-gestion" onSubmit={handleSubmit(({ metodo }) => operar(() => registrarPago(id, metodo)))}>
          <Campo id="metodo-pago" etiqueta="Método de pago">
            <Select id="metodo-pago" disabled={ocupado} {...register('metodo')}>
              {Object.entries(metodos).map(([valor, etiqueta]) => <option key={valor} value={valor}>{etiqueta}</option>)}
            </Select>
          </Campo>
          <Button type="submit" disabled={ocupado}>Declarar pago</Button>
        </form>}
      {rol === 'PESCADOR' && pago.estado === 'POR_CONFIRMAR' && <div className="form-gestion">
        {confirmacion ? <>
          <p>Confirma solo si ya recibiste el importe indicado.</p>
          <div className="acciones-gestion">
            <Button disabled={ocupado} onClick={() => void operar(() => confirmarPago(id))}>Confirmar recepción</Button>
            <Button className="boton-contorno" disabled={ocupado} onClick={() => cambiarConfirmacion(false)}>Volver</Button>
          </div>
        </> : <Button onClick={() => cambiarConfirmacion(true)}>He recibido el pago</Button>}
      </div>}
      {ocupado && <p role="status">Guardando el pago…</p>}
    </>}
  </Card>;
}
