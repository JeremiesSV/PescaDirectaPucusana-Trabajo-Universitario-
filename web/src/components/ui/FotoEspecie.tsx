import { Fish } from 'lucide-react';
import { useState } from 'react';

export function FotoEspecie({ especie }: { especie: string }) {
  const [fallo, registrarFallo] = useState(false);
  const nombre = especie.split('·', 1)[0].trim().toLowerCase();
  const foto = nombre === 'caballa' || nombre === 'scomber japonicus' ? 'caballa'
    : nombre === 'bonito' || nombre === 'sarda chiliensis' ? 'bonito' : null;

  return <div className="oferta-ilustracion" aria-hidden>
    {foto && !fallo
      ? <img src={'/images/' + foto + '.jpg'} alt="" loading="lazy" onError={() => registrarFallo(true)} />
      : <Fish size={54} strokeWidth={1.1} />}
  </div>;
}
