import { Fish, Utensils } from 'lucide-react';
import { Link } from 'react-router-dom';
import { CartaCosta } from '../components/CartaCosta';
import { Card } from '../components/ui/Card';
import { useSesion } from '../features/auth/Sesion';

const etapas = [
  { icono: Fish, titulo: 'Logística y despachos', texto: 'Seguimiento de rutas y entregas.' },
];

export function Inicio() {
  const { usuario } = useSesion();
  return <>
    <section className="hero-publico">
      <div className="ancho hero-interior">
        <div className="hero-copy">
          <p className="sobrelinea"><span /> Comercio pesquero artesanal</p>
          <h1>Del desembarcadero<br className="corte-hero" /> a tu <em>cocina.</em></h1>
          <p className="hero-descripcion">Pesca Directa Pucusana conecta a pescadores artesanales
            con restaurantes y cevicherías para facilitar el comercio directo de productos del mar.</p>
          <div className="hero-acciones">
            {usuario ? <Link className="boton boton-claro" to="/app">Ir a mi panel</Link> : <>
              <Link className="boton boton-claro" to="/registro">Crear cuenta</Link>
              <Link className="boton boton-transparente" to="/iniciar-sesion">Iniciar sesión</Link>
            </>}
          </div>
        </div>
        <CartaCosta />
      </div>
    </section>
    <section className="ancho seccion-publica" aria-labelledby="comunidad">
      <h2 id="comunidad">Una plataforma para la comunidad pesquera</h2>
      <div className="columnas-publicas">
        <Card className="publica-rol"><span className="icono-tile"><Fish aria-hidden /></span>
          <div><h3>Pescadores artesanales</h3><p>Crea tu cuenta para registrar embarcaciones y solicitar turnos de desembarque.</p></div>
        </Card>
        <Card className="publica-rol"><span className="icono-tile"><Utensils aria-hidden /></span>
          <div><h3>Restaurantes y cevicherías</h3><p>Registra tu establecimiento para consultar el catálogo pesquero.</p></div>
        </Card>
      </div>
    </section>
    <section className="seccion-proxima" aria-labelledby="proximo">
      <div className="ancho seccion-publica">
        <h2 id="proximo">Distribución y entregas</h2>
        <div className="tarjetas-proximas">{etapas.map(({icono: Icono, titulo, texto}) =>
          <Card key={titulo}><Icono aria-hidden size={23} /><h3>{titulo}</h3><p>{texto}</p>
          </Card>)}</div>
      </div>
    </section>
  </>;
}
