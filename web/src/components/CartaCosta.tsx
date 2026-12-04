import { Anchor, Compass, MapPin } from 'lucide-react';

export function CartaCosta() {
  return <div className="carta-costa" aria-hidden="true">
    <div className="carta-cuadricula" />
    <div className="carta-onda onda-lejana" /><div className="carta-onda onda-media" />
    <div className="carta-onda onda-cerca" /><div className="carta-onda onda-orilla" />
    <div className="carta-compas"><Compass size={45} strokeWidth={1} /><span>N</span></div>
    <div className="carta-punto"><MapPin size={20} /><strong>Pucusana</strong></div>
    <div className="carta-ancla"><Anchor size={23} strokeWidth={1.4} /></div>
    <div className="carta-pie"><span>LITORAL DE LIMA</span><span>OCÉANO PACÍFICO</span></div>
  </div>;
}
