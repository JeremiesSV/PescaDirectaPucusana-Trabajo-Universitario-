import { Fish, Waves } from 'lucide-react';
import { Link } from 'react-router-dom';

export function Marca({ compacta = false }: { compacta?: boolean }) {
  return <Link to="/" className="marca" aria-label="Pesca Directa Pucusana, inicio">
    <span className="marca-icono" aria-hidden><Fish size={25} strokeWidth={1.8} /><Waves size={22} strokeWidth={1.8} /></span>
    {!compacta && <span><strong>Pesca Directa</strong><small>PUCUSANA</small></span>}
  </Link>;
}
